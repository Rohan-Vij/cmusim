# Rodef Shalom Congregation (now Beit Kulanu), 4905 Fifth Ave: massing notes

OSM `way/158307506` (building=synagogue), slug `rodef_shalom`, collection `RODEF_SHALOM`. **Not CMU: `cmu:false`.**
Massing pass 2026-12-12. Script: `src/massing.py` (re-runnable, saves `blender/rodef_shalom.blend`, runs the lidar check).

## Read this first: the building is past the sim's AOI edge

The sim AOI ends at y = +280 (rasters and lidar cache pad to y = 320). This building runs from y 272 (the Fifth Ave
portal) to y 371, so the stock `hero.mjs ref` output had no lidar for anything north of about v = +18.

- `src/extend_ref.py` rebuilds `ref.json` (points, DSM, DEM, ground) over the whole footprint + 25 m straight from
  the USGS tiles. It uses the same 1 m grid nodes and filters as `pipeline/rasters.py` and `lidar_points.py`. The
  stock file is kept as `ref_aoi.json`. Where the two grids overlap, DSM and DEM agree to 0.0 m (median); the stock
  file's DSM rows y 314-320 were NaN-filled by the pipeline.
- Tile **17TNE589478** (LAZ 88.6 MB, OPR DEM, contractor DSM) is not in `data/raw/lidar`. It was fetched into
  `blender/reference/rodef_shalom/lidar/`, which its own `.gitignore` keeps out of git. TNM URLs:
  `https://rockyweb.usgs.gov/vdelivery/Datasets/Staged/Elevation/LPC/Projects/PA_17County_D24/PA_17Co_1_D24/LAZ/USGS_LPC_PA_17County_D24_17TNE589478.laz`,
  `https://prd-tnm.s3.amazonaws.com/StagedProducts/Elevation/OPR/Projects/PA_17County_D24/PA_17Co_1_D24/TIFF/USGS_OPR_PA_17County_D24_17TNE589478.tif`,
  and the DSM at `.../metadata/PA_17County_D24/PA_17Co_1_D24/spatial_metadata/contractor_provided/maximum_surface_height_raster/17TNE589478.tif`.
- Running `hero.mjs ref rodef_shalom --force` overwrites the extended file. Re-run
  `cd pipeline && uv run python ../blender/reference/rodef_shalom/src/extend_ref.py` after it.
- **Integrate step:** in the sim the terrain stops at y 320 (about v +16..+20 here), so the north half of the hero
  (school wings, chapel, parking-lot side) stands beyond the world edge until the AOI grows north. The procedural
  building has the same problem today.

## Frame and helpers

Frame L (`src/frame.py`): origin O = (160, 300) world, rotated +5.05 deg CCW. x = Ox + u cos - v sin,
y = Oy + u sin + v cos. **u runs ~east** (toward Morewood Ave) and **v runs ~north** (away from Fifth Ave). The temple
front faces **-v** (Fifth Ave). Devonshire St is on the west side (-u), Morewood Ave on the east (+u, beyond the
lawn and the trees), and the parking lot is to the north (+v).
`src/grid.py` (percentile grids), `src/zone.py` (z percentiles in a rectangle), `src/fit_edges.py` (wall lines),
`src/lidar_only.py` (dumps unmatched cells and residuals to `renders/review/lidar_only.json`).

Grade (DEM): Fifth Ave sidewalk 6.05, at the portal 6.3, SE corner 6.6, east lawn 6.3, Morewood side 6.0. Grade
falls to the west and north: west of the sanctuary 4.9, south of the west wing 4.35, Devonshire side 2.8-3.5,
north lot 4.9, north of the chapel 3.9. The west and north faces therefore expose an extra half storey (areaways or
a raised basement).

## Building and sources

- 1906-07 temple by **Palmer & Hornbostel** (Henry Hornbostel), Beaux-Arts. Local yellow/cream brick with glazed and
  coloured terra-cotta trim. The square sanctuary is covered by a **squared dome of green glazed tile** with ribs,
  about 90 ft across at the outer edge. It is a Catalan/Guastavino-type double vault built without structural steel.
  The historical marker reads "Rodef Shalom Temple 1906-07 Palmer and Hornbostel, Architects". NRHP 1979 (NRIS 79002162).
- 1938 religious school wing with J. Leonard Levy Hall, and the Cohen Chapel (Ingham & Boyd). Later social-hall
  and school wings date from 1952-56; sources disagree on the exact dates.
- Google Maps now labels the campus "Beit Kulanu" (Rodef Shalom with Congregation Dor Hadash and Bet Tikvah),
  plus the "Beit Kulanu American Jewish Museum" and the "Biblical Botanical Garden" on the east lawn.
- Sources: SAH Archipedia PA-01-AL118 (https://sah-archipedia.org/node/16966); Wikipedia "Rodef Shalom Congregation";
  NPS NRHP 79002162 (https://npgallery.nps.gov/AssetDetail/NRIS/79002162); HMDB marker 263703
  (https://www.hmdb.org/m.asp?m=263703); Preservation Pittsburgh nomination 2021
  (https://www.preservationpgh.org/nominations-2/2021/11/5/temple-rodef-shalom).
- Google Maps 3D obliques: 8 headings at 90 m plus top-down, 2026-12-12. Used for reference only and not saved.

## Massing objects (`RODEF_SHALOM_MASSING`; frame L; z = NAVD88 - 272)

| Object | Extent (u, v) | z top | What |
|---|---|---|---|
| M_Sanctuary | -4.20..25.10, -18.80..7.80 | 24.30 | sanctuary block, buff brick; roof = gutter ring round the dome |
| M_SanctuaryParapet | 1.30 m band on that outline | 25.60 | terra-cotta cornice / parapet crown (p90 25.6) |
| M_Dome | from the parapet's inner line to the crown square | 24.2 -> 31.6 | four curved green-tile faces, profile `DOME_PROFILE` |
| M_DomeCrown | 3.40..17.30, -12.30..1.20 | drum 31.5 -> 34.0, cap 34.0 -> 36.7 | vertical step (drum), then low glazed cap (`CROWN_CAP`) |
| M_DomeFinial | 9.80..10.80, -6.05..-5.05 | 38.00 | lantern / finial at the apex (DSM max 37.9) |
| M_Front | -1.10..22.30, -27.80..-18.50 | 22.40 | Fifth Ave frontispiece with the great arched portal |
| M_FrontBarrel | u 3.5..16.8, v -26.65..-18.5 | 22.4 -> 24.3 | segmental barrel over the portal bay, running N-S |
| M_FrontAttic | u -1.1..22.3, v -27.8..-26.6 | 22.9 shoulders, 25.6 crown | arched attic over the portal (segment u 1.5..19.8) |
| M_RearOrgan, M_RearUpper | -2..18 x 7.6..11.3; 2..16 x 11.3..15.8 | 22.35, 22.50 | block behind the ark wall |
| M_Chimney | 2.00..4.60, 11.20..13.60 | 30.30 | tall brick stack (visible behind the dome's NW corner) |
| M_StairTower | 16.00..18.30, 11.00..13.60 | 24.65 | |
| M_RearEast | u 15.5..24.6, v 7.6..17.5 (L) | 19.60 | |
| M_WestWing (+ M_WestParapet 0.8 m band to 15.10) | -28.27..2.00, 11.30..50.70 (OSM bends) | 13.40 | 1938 school wing, 2 storeys on the Devonshire side |
| M_WestUpper | -24.60..2.80, 23.80..37.70 | 17.10 | third storey block |
| M_WestStrip | -28.27..-24.60, 21.90..40.50 | 16.05 | west edge band of the upper block |
| M_Middle | -1.0/1.3..28.0, 11.3..50.7 minus the court | 15.30 | infill between the wings |
| M_Court | 4.50..15.50, 15.80..20.50 | 12.20 | low roof / light court behind the ark block |
| M_MidRaised | 8.30..19.50, 39.50..43.50 | 18.55 | raised hall roof |
| M_MidRidge | 19.50..28.00, 18.50..21.60 | 18.20 | raised strip next to the hall skylight |
| M_Oval | ellipse c (22.8, 48.75), r 4.6 x 5.25 | 17.00 | oval rotunda roof (flat, with a ring in imagery) on the north side |
| M_Neck | 18.40..27.10, 50.70..55.80 | 13.50 | link to the chapel |
| M_HallLink | 24.60..28.00, 6.20..17.50 | 15.20 | |
| M_Hall | 28.00..39.15, 6.20..35.50 | 16.80 | hall east of the sanctuary |
| M_HallRidge | 28.00..39.15, 16.80..19.60 | 18.50 | |
| M_HallSkylight | hip on 30.2..36.8 x 19.6..35.3 | 16.75 -> 18.30 | blue-green glazed gable skylight (Google 3D) |
| M_HallN, M_HallTower | 28..39.15 x 35.5..41.0; 33..38 x 35.5..41.3 | 15.20, 17.10 | |
| M_E1, M_E1b | 39.15..43.00 x 12.45..34.5 / 34.5..41.0 | 14.40, 12.10 | |
| M_EastWing | 43.00..59.30, 12.45..42.10 | 14.80 | 1950s east wing (social hall), facing the east lawn |
| M_EastWing2 | 59.30..64.20, 12.45..42.10 | 14.45 | |
| M_EastWing3 (+3N 11.95, 3S 12.05) | 64.20..75.77, 12.45..42.10 (OSM bends) | 12.85 | east end toward Morewood Ave |
| M_North | 28.00..53.80, 41.00..51.00 | 15.10 | north strip on the parking lot |
| M_RTU_* | see script | 15.85-16.0, 12.9 | rooftop units (MAT_MetalPanel) |
| M_Chapel (+ M_ChapelRidge 14.90 on 19.8..26 x 53.5..67.3) | 12.75..32.60, 55.80..67.30 | 14.10 | Bet Tikvah chapel. **Green tile roofs**: two humped green vaults either side of a central spine in imagery |
| M_ChapelPorch | 18.00..28.20, 67.30..69.30 | 13.00 | arched entrance bay on the lot (green tile hood) |
| M_ChapelCanopy | 18.50..25.50, 69.30..72.30 | slab 8.85..9.35 | flat drop-off canopy (flat lidar 9.1-9.6; outside OSM). Posts are facade work |

Lines measured with `fit_edges.py` (p1/p99 of returns at roof height). The sanctuary walls sit about 0.7 m west of
the OSM outline (lidar -4.2..25.1 against OSM -3.5..25.4). Elsewhere the OSM outline matches the lidar to 0.5 m or
better.

## Facades: what the facade pass should build

- **Front (south, Fifth Ave, -v face of M_Front at v -27.8):** a symmetrical frontispiece in cream terra cotta and
  buff brick. One great round arch, about 14 m span, springing from piers at u ~3.5 and 16.8 and rising almost to the
  attic, is filled with a glazed lunette and three bronze entrance doors under it. The segmental attic (M_FrontAttic)
  crowns it. A wide flight of steps runs down to the Fifth Ave sidewalk (grade 6.05, portal landing about 6.3-6.6)
  across most of the frontage, with red-brick paving and cheek walls in front. Side bays u -1.1..3.5 and 16.8..22.3
  are plain brick with terra-cotta bands. Find the step count from Street View.
- **Sanctuary east and west faces (u 25.1 / -4.2):** each has a giant arch holding **three tall round-headed
  windows** (seen from 45/90/315 deg). Pilasters/towers at the corners carry the cornice at 25.6. The north face is
  mostly hidden by the rear blocks.
- **Dome:** green glazed tile faces (MAT_GlazedTileGreen) divided by cream terra-cotta ribs. Imagery shows about 4
  ribs per face plus the hips. The crown drum is cream terra cotta. The cap is a glazed skylight (pyramid) with a
  small lantern/finial on top.
- **West wing (Devonshire side, u -28.2):** 3 storeys of tall windows, often ganged into ribbons, in buff brick. Grade
  here is 2.8-3.5, so a raised basement is exposed. Its south face (v 11.3) looks onto a garden next to the sanctuary.
- **East wing (east lawn / Biblical Botanical Garden, v 12.45 south face and u 75.8 east face):** buff brick, 2
  storeys. A row of large windows faces the lawn. A one-storey colonnade/terrace sits between the sanctuary and the
  east wing (paved terrace u 25..40, v 6..12 in imagery).
- **North (parking lot):** service doors. The Bet Tikvah chapel entrance is an arched opening under the green
  vault, with the flat canopy in front. The oval rotunda is visible from the lot.
- Materials used: MAT_BuffBrick, MAT_TerraCotta, MAT_GlazedTileGreen (new), MAT_RoofMembraneDark,
  MAT_SkylightGlass, MAT_MetalPanel.
- Floor heights: sanctuary walls rise from grade 6.3 to the 25.6 cornice, about 19 m and one storey inside. The front
  side bays reach 22.4. The west wing is 2 storeys (13.4, about 8 m over grade 5) with a third storey to 17.1. The
  east wing roofs are at 14.8 (about 8.5 m, 2 tall storeys).

## Lidar check (`hero/verify.json`)

roof_residual_median_abs **0.07**, p95 **0.386**, cells_model_only_beyond_1m **0**, iou_lidar_tolerant **0.9276**
(gate 0.95 missed). Of the 444 lidar-only cells, **none** are inside the footprint:

- 278 are more than 7 m above grade and sit just outside the walls: tree crowns at z 18-25, above the adjacent
  roofs (12-15). They are on the east lawn toward Morewood (u 64-80), along Devonshire (u -36..-28 at the
  NW and SW corners) and on the Fifth Ave lawn east of the portal (u 18-30, v -36..-22).
- 90 are under 4.5 m: hedges, low garden walls, parked cars in the north lot (u 55-62, v 42-51, z ~7),
  and an awning or cars along the east wing's north face (v 43).
- 76 are 4.5-7 m: tree edges, plus a low object at u 56-60, v 2-5 on the south lawn (p50 9.4, ~3 m high, possibly
  a garden pavilion or sukkah; not modelled).

Without the tree cells (h >= 7 m) the IoU is 0.972. Without the trees and the low cells it is 0.987. The export pass
should pass `--accept-iou "tree crowns on the east lawn, Devonshire side and Fifth Ave lawn hug the walls
(278 of 444 lidar-only cells are > 7 m above grade outside the footprint); none inside the footprint; IoU without
them 0.972"`.

Remaining residuals over 0.6 m: a light well at u 13.6-15.4, v 32-34 (roof 11-12, not cut), small rooftop
units on M_Middle (16.0-16.4 at u 5, v 25 and u 14-18, v 28-30), the west-wing parapet band (16.7 against 16.05).

## Uncertainties

- The dome profile is lofted between two squares from the west and north sections. The south and east haunches
  differ by up to ~1 m in the first 1.5 m (the south face is shorter: crown edge 6.5 m in against 7.4 m on the
  west).
- Whether the crown step (31.6 -> 34.0) is a vertical glazed clerestory or a terra-cotta drum. Imagery shows a
  glazed pyramid cap on top.
- Chapel roof form: the lidar is nearly flat at 14.1 with a 14.9 spine, but imagery shows two rounded green vaults.
  The facade pass may reshape it within the same envelope.
- The chapel canopy is outside the OSM outline and could be a pergola. Its flat lidar points make a slab the best
  guess.
- Wing dates (1938 against 1950s) are assigned from the literature and the brick and window styles, not confirmed
  per block.

## Facades (pass 2, 2026-12-12)

Script: `src/facades.py` (re-runnable). It re-runs `massing.py` in-process (no verify, no save), knifes every window
and door pane into the massing face it lies on (118 panes in 19 faces, 0 loose), builds `RODEF_SHALOM_FACADE_{S,E,W,N}`,
`_ROOFS`, `_WINDOW_DETAIL`, `_TRIM_DETAIL`, `_RAIL_DETAIL`, `_SIGN_DETAIL` (all detail collections and ROOFS have
`cm_collide = 0`), adds box UVs and saves. Comparison renders: `renders/facades/{front,front_close,se,sw,dev,more,lot}.png`.

Survey: Google Street View from Fifth Ave in front of the portal and at the SE corner (Sep 2026), from Devonshire St at the
school entrance and the SW corner (Sep 2025), from Morewood Ave (Sep 2023) and from the parking lot (Nov 2020). Reference
only; nothing saved or traced.

**Massing changes made in this pass (in `massing.py`, backup `massing_prefacades.py.bak`):**
- `M_EastWing3` now stops at the recessed wall (u 73.92). The 1.85 m step to u 75.77 (v 18.4..36.0) is the Morewood Ave
  portico, so it is now `M_EastPortico`, a slab from 11.70 to 12.85. The roof top is unchanged.
- `M_Chapel` walls now stop at the cornice (13.45). Two green-tile barrel vaults run along v either side of the spine,
  `M_ChapelVaultW` (u 12.75..19.8) and `M_ChapelVaultE` (u 26..32.6), springing at 13.40 with the crown at 14.55. The
  Street View from the lot shows ribbed green vaults over the cornice, and their mean height is about the lidar p50 of 14.07.

**What is modelled:**
- **Fifth Ave front (S):** the flat frontispiece has an archivolt (r 5.5..6.6, plus an outer roll to 6.95) round the
  semicircular lunette (springing 12.6, top 18.1). The lunette is dark glazing with an 11-bar radial fan, three
  concentric bars and a hub. There is a keystone cartouche, and pedestal blocks at the arch feet that project 0.9 and
  rise to 8.6. Below the lunette is a frieze band (11.0..12.6) with nine glazed green panels. The gabled aedicule over
  the middle door carries a menorah relief. Three doors (2.5 m wide, sill 6.95, segmental grille tympana to 10.9) stand
  between decorated pilasters. The attic has a segmental coping and a frieze band 2.0-2.75 m below the top with green
  diamonds. Each side bay has a small window (u 1.5 / 19.7, z 9.6-11.4), a square medallion, a string course at 12.0,
  corner strips and a stone plinth to 7.9.
- **Sanctuary east and west faces:** a giant arch (springing 17.2, r 5.4..6.2) holds three round-headed windows
  (v -7.8 / -5.5 / -3.2, 1.5 m wide, sill 10.2, head 19.85). Each window has a mullion and a transom. There are
  corner piers, a band at 8.6-9.0, a cornice at 23.6-24.3 with modillions, and a base course. The sanctuary's exposed
  south corners have a matching cornice.
- **Dome:** cream terra-cotta ribs on the green tile, 4 per face plus the 4 hips, follow the lofted profile. The crown
  drum has pilaster strips and a band at 33.7-34.05.
- **Devonshire St school entrance (W, u -28.24):** three round-arched doorways at v 27.35 / 30.75 / 34.15. Each has an
  oak double door (sill 4.45, head 7.05), a glazed transom arch to 8.6 with bars, and two stepped brick reveal orders.
  Tall slit windows with glazing bars stand at v 22.65 and 38.85 (5.0..11.6), with two roundels at 14.3 and a band at
  12.9-13.2. A base course to 4.3 is replaced by a thin band where the basement windows are (north segment, z 3.25-3.95).
  The south segment has two rows of three windows.
- **West wing, garden (S, v 11.3) and lot (N, v 50.7) faces:** two rows of mullioned windows, plus basement windows on
  the lot side where the grade is below 2.95.
- **Hall pavilion on the Fifth Ave lawn (S face of M_Hall, v 6.2):** a perforated terra-cotta block screen (11 x 7
  blocks over dark glazing, 11.7-16.1) on a lintel beam. Flush piers make three bays: glazed centre doors with a
  transom, and red-brown side doors. There is a landing in front.
- **East wing south faces (v 12.45, the lawn):** lower windows 7.0-9.4, and upper square windows 10.4-11.8 in deep
  frames on the 14.8 / 14.45 blocks. The 12.05 block has the lower row only.
- **Morewood Ave portico (E):** eight square piers (u 75.02..75.50, v 18.7..35.7) under the slab, with a fascia lip.
  The porch floor is at 6.22. Three oak doors in the middle bays have transoms; the side bays have high windows.
- **North (lot):** the north block (v 51) has three rows of eight windows and a service door. The east wing's north
  face (v 42.1) has windows. The chapel has a cornice at 12.95-13.45, brick pilaster strips, a base course and cream
  ribs across both vaults. The porte-cochere has two brick piers (u 18.55-19.65 and 24.35-25.45, v 70.9-72.3) under
  the canopy slab, a fascia band and a porch cornice. The glazed chapel entrance doors have a transom.
- **Roofs:** copings on every flat roof and on the west-wing parapet, a chimney cap, and glazing bars over the hall's
  hipped skylight.
- **Materials (8, the pack limit):** MAT_BuffBrick, MAT_TerraCotta, MAT_GlazedTileGreen, MAT_RoofMembraneDark (also
  the handrails), MAT_SkylightGlass, MAT_MetalPanel (mullions and glazing bars), MAT_GlassDark (shared) and MAT_DoorOak
  (shared, all doors).
- **Sign:** `SIGN_1` on the archivolt is a note only, because the inscription runs round the curve: Isaiah 56:7,
  "MY HOUSE SHALL BE CALLED A HOUSE OF PRAYER FOR ALL PEOPLES". Part of it is legible in Street View ("...SHALL BE
  CALLED A HOUSE OF..."), and the rest is the known verse.

## Entrances

Each entry gives the doors' frame-L position and the sill level (z = NAVD88 - 272).

| Entrance | Faces | Doors (frame L) | Sill | Approach (modelled) |
|---|---|---|---|---|
| Main portal (sanctuary) | Fifth Ave sidewalk | 3 doors, u 6.9 / 10.6 / 14.3 on v -27.8 | 6.95 | landing to v -28.7; 4 even risers of 0.145 to the red-brick paving (ground 6.37 at v -30.1); 2 handrails at u 8.75 / 12.45 |
| School / Levy Hall entrance | Devonshire St sidewalk | 3 arched doors, v 27.35 / 30.75 / 34.15 on u -28.24 | 4.45 | 2.0 m landing; 3 risers, a 4.7 m landing, 5 risers (0.17; last 0.12) to the walk at u -37.7 (ground 2.97); cheek walls; 4 handrails |
| Hall pavilion (museum / social hall) | Fifth Ave lawn terrace, east of the sanctuary | u 29.2-31.0, 32.55-34.6 (glazed), 36.15-37.95 on v 6.2 | 6.34 | 0.6 m landing; the terrace and the gate are landscape |
| Morewood Ave portico | Morewood Ave walk | 3 doors, v 24.8 / 27.2 / 29.6 on u 73.92 | 6.22 | porch floor u 73.92-75.77 (one 0.21 riser to the walk at 6.01) |
| Bet Tikvah chapel / porte-cochere | north parking lot | u 20.9-23.1 on v 69.3 | 4.22 | entrance slab to v 72.2 under the canopy (lot 3.94) |
| Service door | north parking lot | u 44.0-45.6 on v 51.0 | 5.10 (grade) | none |

## Landscape hand-off

- Fifth Ave forecourt: red-brick paving between the steps' foot (v -30.1) and the sidewalk, u 3..18. The low stone cheek
  and plinth walls continue east and west along the sidewalk from the front (u -6..0 and 21..28, v -29..-30).
- Fifth Ave lawn east of the portal: the hedges, the gated walk to the hall pavilion (u 33, v -30..4), the paved terrace
  in front of the pavilion (u 25..40, v 0..6), and the HMDB historical marker and the congregation sign at the hedge
  (about u 30, v -31).
- Fifth Ave sidewalk flight (review): below the raised red-brick forecourt there is a second, lower flight of about 2 risers
  across the whole frontage (u about -1..22, v about -31..-34), with 2 more handrails. Not modelled: the collider reads
  the 5.98 -> 6.23 rise as a ramp.
- The Devonshire St walk below the school steps (u -37.7..-40) and the hedges either side.
- The garden between the west wing and the sanctuary (u -28..-4, v -18..11): a wooden pergola/sukkah (Street View 2025)
  and the iron fence along Devonshire.
- The Biblical Botanical Garden on the east lawn (u 40..80, v -30..12), including the low object at u 56-60, v 2-5.
- The Morewood Ave forecourt: the planters either side of the portico steps (u 76..80, v 15..39) and the walk to the
  sidewalk.
- The north parking lot, its islands and planting (the red maple at about u 15, v 75), and the drive under the
  porte-cochere.

## Facade uncertainties

- The front door leaves are MAT_DoorOak, but they read darker in Street View (dark bronze or stained wood). No
  material slot was left for a separate dark door material.
- The front recess depth is not modelled. The doors and lunette sit on the massing plane, and the arch surround
  projects 0.3-0.9 m in front of it. The same applies to the Devonshire reveals and the hall pavilion.
- West wing window counts and positions away from the Devonshire entrance are generic. The obliques show ribbons of
  tall windows, and Street View only covers the entrance bay well.
- The chapel vault form is a reading of one oblique street view: the vaults' axis could run along u.
- The hall pavilion screen is drawn as a regular grid of blocks. The real one is a patterned perforated relief.

Lidar check after facades: iou_lidar_tolerant **0.9317** (massing 0.9276; gate 0.95 still needs the waiver above),
roof_residual_median_abs 0.07, p95 0.40, cells_model_only_beyond_1m 0, model_max_z 38.0 / dsm 37.9. Stats: 18,264
triangles, 8 materials, SHADOW 1,186 / 3,000, COLLIDER 15,714 / 16,000 (close to the budget: add new relief to a
`_DETAIL` collection).

## Export pass (2026-12-12)

The review fixes are listed in REVIEW.md under "Fixes after review". Massing changes: the sanctuary parapet ring is
replaced by flat S and N legs, 4 corner piers (26.0) and the segmental E/W slabs `M_SanctuaryArchW/E` (`S_ARCH`), with
`Z_S_ROOF` 22.4 and a vertical dome foot band 22.4 -> 24.3. The chimney now starts at u 1.95, and the front barrel is
trimmed to u 3.5..16.8. Model: 18,500 tris, COLLIDER 15,886 / 16,000. Glb `public/models/rodef_shalom.glb`
(594.3 kB, 8 primitives). Manifest `data/heroes/rodef_shalom.json` (`cmu: false`, hideProcedural empty: no other
OSM building lies in the footprint).
