# Carnegie Museum of Natural History, `carnegie_natural_history`: massing notes (pass 1)

OSM `way/154257481`, 4400 Forbes Ave. **Not CMU** (`cmu:false`). It is part of the Carnegie Institute and Library complex
(relation 16196638). Only this outline is modelled. The neighbours are other lanes or heroes:

| Neighbour | OSM | Status | Shared line (plan frame) |
|---|---|---|---|
| Carnegie Music Hall | way/154257484 | parallel lane `carnegie_music_hall` | west: u = -483.5 (OSM party line). The Forbes range ridge (28.4) runs on west into the Music Hall |
| Carnegie Library | way/31899524 | parallel lane `carnegie_library_oakland` | v = -62.6 (west of u -450.4), then u = -450.4 south to v -130.4. Cross wings A and C run on west into the Library |
| Carnegie Museum of Art (Scaife) | way/31899525 | hero (`data/heroes/carnegie_museum_of_art.json`) | east: u = -398.6, where its wing's massing ends. The Forbes range hip ends there (OSM says -402.75) |
| Alcohol House, Botany Hall | way/329218882, way/1581787346 | out of scope | |

**For the neighbouring lanes:** match `MAT_Sandstone` (0.62, 0.58, 0.50), `MAT_MetalRoof` and the roof lines below
(Forbes ridge 28.4 at v -15.1; cross wing A ridge 25.4 at v -70.9; cross wing C ridge 25.25 at v -122.9; eaves 19.9-20.8)
so that the complex reads as one building.

## Facts (published)

- The original Carnegie Library and Music Hall opened in 1895 (Longfellow, Alden & Harlow, who won a 97-firm competition).
  The 1903-07 expansion (Alden & Harlow) added the dinosaur hall, the Music Hall foyer, the **Hall of Architecture** (with
  life-size casts) and the **Hall of Sculpture** (modelled on the Parthenon's inner sanctuary). The twin Venetian towers
  ("donkey's ears") came off during the expansion. Style: Beaux-Arts (expansion) on a Romanesque/Renaissance core.
  The 2007 "Dinosaurs in Their Time" fit-out sits in the dinosaur hall block.
- Sources: carnegiemuseums.org/carnegie-magazine/fall-2020/closer-look-an-ever-expanding-palace-of-culture/,
  sah-archipedia.org/buildings/PA-01-AL41 (Carnegie Institute and Carnegie Library, not readable by fetch, 403).
- **Stone type is not confirmed** by any source found. Google 3D shows a light grey-buff ashlar, used here as `MAT_Sandstone`.

## Frame and lidar

Plan frame `TH = 18.5°` (CCW from east), the same as `carnegie_museum_of_art`: **u** runs ENE along Forbes Ave, **v** runs
NNW (north = the Forbes front). `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH` (helper `W(u, v)` in `src/massing.py`).
The ref (428,967 points) covers the whole outline. The AOI now reaches x −600, so no ref extension is needed (unlike the Art museum).
The OSM outline sits about 1-2.5 m north of the lidar walls (Forbes face OSM -5.6 / lidar -6.6; big-hall south wall
OSM -62.6 / lidar -65.3). The south wing's west end is 2.4 m short of OSM (-477.0 / -474.6). The massing follows the lidar.

## Massing objects (`CARNEGIE_NATURAL_HISTORY_MASSING`, 50 objects, 796 tris)

All roof numbers below are the point fits. The script adds `LIFT = 0.2` to sloped roofs because the 1 m max-surface DSM
reads about 0.2 m above the fitted planes (ridges, cornices, glazing bars).

| Object | Plan (u, v) | Roof (z local) | What it is |
|---|---|---|---|
| `M_Front_W` | u -483.5..-432.5 × v -24.5..-6.6 | gable along u, ridge 28.42 at v -15.12, S slope 0.446, N slope 0.59 to a flat cornice band 24.35 (v -8.3..-6.6) | Forbes range, west part (Hall of Sculpture side; skylit) |
| `M_Front_E` | u -432.5..-398.6 × v -24.5..-6.5 | ridge 29.65 at v -14.86, slopes 0.585, **hipped at the Art museum end** (slope 0.6) | Forbes range, east part |
| `M_Front_Band` | u -443..-398.6 × v -6.6..-3.8 | flat 24.6 | projecting north bay band east of the step at u -443 |
| `M_Pavilion` | u -435..-407.3 × v -5..3.5 | hip, ridge 26.57 at v -1.77, eaves 24.55 S / 23.3 N, end slope 0.5 | Forbes entrance pavilion |
| `M_Portico_Roof`, `_Attic`, `_PierW/E`, `M_Statue_W/E` | u -433..-409 × v 3.5..10.3 | roof slab 17.8..20.2, attic 22.3, corner piers 22.6, statue blocks 26.5 | **open portico**: lidar sees returns at 3-17 m under the roof, so it is columns, not a solid block. The facade pass should add the colonnade between the piers |
| `M_Hall` | u -481.3..-439.6 × v -65.3..-24.3 | four planes, slope 0.416-0.424, eaves W 30.34 / E 30.93 / S 30.47 / N 31.10, meeting a lantern ring at 37.6 | **the big top-lit hall (Hall of Architecture)**: glazed pyramid roof |
| (lantern) | u -464.0..-455.3 × v -48.3..-39.7 | vertical clerestory 37.6..39.9, pyramid to 41.6 | lantern, **0.75 m E and 0.8 m N of the hall's centre** |
| `M_Hall_Finial` | u -461.3..-458.5 × v -45.3..-42.7 | 44.3 | finial / vent on the lantern |
| `M_WestStrip` | u -483.8..-481.3 × v -65.3..-24.3 | flat 18.8 | light well / gutter strip against the Music Hall |
| `M_Shed` | u -439.6..-435.3 × v -65..-24.5 | lean-to 27.3 → 25.0 (east) | against the hall's east wall |
| `M_Gable_1` | u -435.3..-418 × v -65..-24.5 | N-S gable ridge 26.23 at u -426.75, slopes 0.59 | skylit gallery |
| `M_Wing_B`, `M_Wing_B2` | u -418..-401.5 × v -79.5..-24.5 / -115.5..-79.5 | N-S gable ridge 25.38 at u -409.94 / 25.2 at u -409.5 | long east wing (east eave 20.2-20.6) |
| `M_Cross_A` | u -450.4..-393.0 × v -80..-62.5 | E-W gable ridge 25.38 at v -70.88, eaves 19.9 S / 20.35 N, **hipped east end** | cross wing A; runs on west into the Library |
| `M_Cross_C` | u -450.4..-393.0 × v -132.3..-115.2 | ridge 25.25 at v -122.9, eaves 19.85 S / 20.8 N, hipped east end | cross wing C; runs on west into the Library |
| `M_Dino_Base` | u -450.4..-428.5 × v -115.5..-79.8 | flat 19.5 | dinosaur hall block (flat roofs, rust-coloured and white in Google 3D) |
| `M_Dino_Mon_1..4`, `_4b` | see script | 22.45, 22.45, 24.15, 24.8 / 25.9 | raised roof monitors / plant boxes on it |
| `M_Dino_Slope`, `M_Dino_Flat` | u -429.5..-411 × v -115.5..-77.5 | slope 0.6 from 20.4 to a 24.0-24.45 plateau; flat 23.55 | the higher part of the dinosaur block against wing B |
| `M_Link_1..3` | u -462.5..-420.5 × v -150..-124 | three N-S gables, ridges 25.32 / 23.79 / 25.17 at u -452.81 / -440.4 / -428.13 | links between cross wing C and the south wing |
| `M_South_E` | u -474.6..-406.7 × v -158.6..-141.4 | hip, ridge 25.15 at v -149.8, eaves 20.3, slope 0.57 | south wing |
| `M_Spine`, `M_Spine_N`, `_NBump` | u -446..-431.5 × v -161.5..-139.5 | flat 25.35 / 24.2 / 25.6 | raised block on the apse axis |
| `M_Apse` | centre (-440.2, -158.25), R 14.0, south half | cone, apex 25.15, slope 0.277 (fit median abs residual 0.05), rim 21.3 | **half-round apse** at the south end |
| `M_Turret_1/2` | octagons r 2.4 at (-428.2, -165.8) / (-452.4, -165.8) | 15.0 | round stair turrets at the apse shoulders, lower than the apse |
| `M_RTU_1..11`, `M_Chimney_1/2` | `RTUS` list in the script | 23.3-29.3 | rooftop units, vents, skylight hoods and two chimney stacks (compact DSM clusters, `src/_rtus.py`) |

Materials: `MAT_Sandstone` (new; walls), `MAT_MetalRoof` (hipped and gabled roofs; most are skylights, see below),
`MAT_RoofMembrane` (flat roofs of the dinosaur block and the portico).

## Ground and floor levels

The DEM is nearly level: Forbes face 1.7 (west) to 2.6 (pavilion), portico front 2.4, apse 1.8, south wing west end 1.8,
east end 0.7. **On the east side (wing B, cross wing C) the ground drops to −1.4** at the Art museum's south lot.
- Eaves sit at 19.9-20.8 around the halls and 24.2-24.8 on the Forbes range, so the walls are about 18-23 m of ashlar,
  with a raised basement storey on the east. The hall eave reaches 30.3-31.1.
- Floor-to-floor is unknown. In a Beaux-Arts museum of this scale, expect a rusticated ground floor of about 6-7 m and a
  piano nobile of about 9-10 m (top-lit galleries), with a cornice at the eave. Check this against Street View.
- **North of the Forbes face (v -1..+16, u -484..-436) the lidar has a flat 8.6 surface over a DEM of 1.3** (a raised
  terrace or deck, outside the outline). If it is a terrace, the Forbes ground floor sits about 7 m above the street.
  The facade pass must confirm this in Street View before placing doors.

## Elevations (Google 3D obliques, 8 headings + top-down, Dec 2026; reference only)

- **Roofs**: almost every hipped/gabled roof is a long **skylight** (grey glazing in metal bars, rows of panes). The big
  hall has a glazed pyramid and a glazed lantern. The dinosaur block's flat roofs are rust-red and white membrane with plant boxes.
- **Forbes (north)**: a long ashlar front with a central entrance pavilion and a projecting portico (corner statues). Dippy
  the Dinosaur stands on the lawn east of it, and the Galileo sculpture (1907, J. Massey Rhind) is on the front.
- **East (Art museum court / south lot)**: plain ashlar walls of wings B and C with hipped ends. Cross wing A's hipped
  end faces the Art museum's Sculpture Court.
- **South**: the apse with round-arched windows in its drum (obliques) and two turrets at its shoulders. The south wing
  runs both ways with hipped ends.
- **Courts**: a court west of the link gables, between cross wing C and the south wing (the Library side), and a court east
  of the links (Alcohol House stands in it).

## Lidar check (`node scripts/hero.mjs verify carnegie_natural_history`)

`roof_residual_median_abs` **0.081**, `roof_residual_p95_abs` **0.384**, `roof_bias_median` 0.021, `cells_model_only_beyond_1m`
**0**, `iou_lidar_tolerant` **0.8875**, `iou_lidar` 0.834, `iou_osm` 0.915, cells compared 2252. `gate_missed` [] (with the waiver).
`targets_missed` is the IoU only. `src/iou_cells.py` reproduces it (0.8876) and attributes every lidar-only cell:

| cells | cause | inside OSM outline |
|---|---|---|
| 459 | the abutting Carnegie Library (other lane) | 2 |
| 325 | the abutting Carnegie Music Hall (other lane) | 0 |
| 74 | the Carnegie Museum of Art hero | 1 |
| 13 | Alcohol House (out of scope) | 0 |
| 194 | the raised Forbes terrace/deck (z 8.6) and the portico's surroundings, outside the outline | 0 |
| 327 | trees and shrubs (rough or low canopy) | 0 |
| 64 | other: mostly a 25 m tree crown at the SW corner (u -482..-474, v -162..-151), plus edge cells | 26 |

Without the neighbours the IoU would be about 0.95. (Massing-pass waiver below; **superseded by the facade-pass text in "Facades"**, which the export pass must use.)

```
node scripts/hero.mjs verify carnegie_natural_history --accept-iou "All 1456 lidar-only cells lie outside the massing and are not museum structure (src/iou_cells.py): 325 the abutting Carnegie Music Hall, 459 the abutting Carnegie Library, 74 the Carnegie Museum of Art hero, 13 Alcohol House (all separate OSM ways), 194 the raised Forbes front terrace/deck (z 8.6) and portico surroundings outside the outline, 327 trees and shrubs, 64 other (mostly a 25 m tree canopy at the SW corner). 0 model-only cells; roof residual median 0.08 m, p95 0.38 m."
```

`hero.mjs stats`: 796 tris, 50 objects, 3 materials, SHADOW 782/3000, COLLIDER 782/16000, ok.

## Scripts (`src/`)

- `massing.py`: rebuilds `CARNEGIE_NATURAL_HISTORY_MASSING` and saves; also writes `src/_plan.json`. If `__name__ == "__v__"`
  it does not save (for a facades.py that execs it).
- `iou_cells.py`: lidar-only attribution (run from `pipeline/` after `_dump_top.py`).
- Analysis aids (underscore): `_dump_top.py` (Blender: model top on the DSM grid → `_model_top.npy`), `_resid.py`
  (residual map → `renders/resid_*.png`), `_objres.py` (per-object residuals), `_rtus.py` (compact DSM clusters above the
  model), `_prof.py` (point profiles), `_fitgable.py` (robust gable fits), `_cmp.py`, `_hill.py`, `_uv_plot.py`, `_dsm_plot.py`.
  `_pts.npy` caches the points in the plan frame.

## Uncertainties

1. **The portico** (v 3.5..10.3): open, with columns implied by the under-roof returns. The column count and positions are
   not modelled. The two end piers are placeholders for the facade pass.
2. **The Forbes terrace/deck at 8.6** in front of the west part of the Forbes face. It is not in the outline, and its nature
   is unconfirmed. It decides where the ground-floor doors and the rusticated base go on that face.
3. **Party lines** with the Music Hall (u -483.5) and the Library (u -450.4 / v -62.6) are OSM lines through continuous roofs.
   Cross wings A and C, Link 1 and the Forbes range end with vertical cut faces there, which the neighbouring lanes' roofs
   should meet at the same heights. `M_Link_1` stops at v -130.4 (the Library line), so its ridge north of that is the Library lane's.
4. The **Art museum boundary** is u -398.6 (lidar, its massing's west end), 4 m east of OSM. The Forbes range's east hip
   ends there.
5. Which hall is which inside the Institute (Hall of Architecture = the big pyramid hall; Hall of Sculpture = the Forbes range
   skylight east of it?) is inferred from the published list, not from a plan.
6. The stone type and colour are unconfirmed (no source). The roof glazing is not separated from the metal in this pass.
7. The front-range hip at the Art end runs about 0.3 m high in the DSM, and `M_Front_W`'s north slope between u -437
   and -433 is about 0.5 m low (the step to `M_Front_E` is a hip on the north side, modelled as a straight step at -432.5).

## Facades (pass 2)

`src/facades.py` re-runs `massing.py` (no save), edits the massing, rebuilds every other child collection of
`CARNEGIE_NATURAL_HISTORY`, adds box UVs, runs the lidar check and saves. It is re-runnable (about 13 s).

### Evidence (reference only; nothing saved or traced)

- **Street View, Sep 2026, Forbes Ave in front of the portico** (u -422.5, v +26), headings 140 / 163 / 165 / 205 / 225:
  - **Portico:** a rusticated base storey with **three round-arched doorways** (dark doors, dark fanlights) at the top of
    a short flight of steps. Two large pedestals flank the steps, each carrying a **seated bronze figure**.
  - **Loggia:** a balustrade at the loggia floor, then **four fluted Corinthian columns in antis** between two piers.
    Each pier has an engaged column on its inner corner and a tall sunk panel.
  - **Frieze names (legible):** **FRANKLIN · BRAMANTE · PHIDIAS** between the piers (read east to west, as seen from
    the street), **DARWIN** on the east pier and **ICTINVS** on the west pier.
  - **Above the frieze:** a cornice, an attic balustrade between the piers, and a sculpture group on each pier.
  - **Loggia back wall:** three arched niches above the balustrade, with panels over them.
- **Street View, same pano, heading 205-225, the Forbes range west of the portico:**
  - **Rustication and windows:** channel-rusticated ashlar, and tall **round-arched windows** with Corinthian pilasters
    between them.
  - **Entablature:** an architrave and a frieze inscription. Only "THIS BUILDING DEDICATED TO LITERA…" is legible; the
    rest is behind trees and lamp posts.
  - **Cornice and attic:** a modillion cornice, then a high plain attic.
- **Street View, Sep 2026, Forbes Ave at u -456:** the **flat 8.6 m "terrace"** of the massing notes is a **tall clipped
  hedge** (a block of pleached trees) standing in front of the whole west range. It is not a deck. The Forbes ground
  storey is at street level behind it. A low "CARNEGIE INSTITUTE" sign stands on the sidewalk (landscape, not the hero).
- **Google 3D, Dec 2026, close oblique of the west range from the north:**
  - **Centre:** a recessed centre of **nine arched windows** with pilasters, between projecting end bays that each have
    **two blind arches**.
  - **East end bay:** u -443..-435 (the massing's `M_Front_Band` step).
  - **West end bay:** u -488..-479, split by the Music Hall party line. That is the Music Hall lane's 1.9 m step: the
    face is at v -4.7 there, against -6.6 in the centre.
- **Google 3D, south (apse) and east (Art museum court) obliques:**
  - **Storeys on every wing:** a rusticated ground storey with rectangular windows, a belt course, **round-arched
    piano-nobile windows**, and **small square windows in the frieze** under the main cornice.
  - **Apse:** its drum has the same three tiers, with pilasters between the bays and a ribbed conical metal roof.
  - **Turrets:** plain cylinders with small windows.
  - **Dinosaur hall:** a raised monitor whose east face is a grid of glass.
  - **Glazed roofs:** the Forbes range, the pavilion, the hall's pyramid and lantern, the gallery gable and lean-to east
    of the hall, and the long east wing carry long glazing strips. The cross wings, links, south wing and apse are plain
    grey metal.

### Levels used (z local)

The main cornice is at **20.2** on the Forbes range, matching the Music Hall (20.2) and the Library (20.1-20.3). On the
wings it sits at the eave (19.9-20.8). The frieze is 17.5-18.7, against 17.5-19.3 on the Library.

| Element | z (local) |
|---|---|
| Granite water table | ground -0.4 .. +1.0 |
| Ground-storey windows | 3.6-6.6 |
| Belt course | 8.4-8.85 |
| Piano-nobile arched windows | sill 9.8, crown 14.4 (2.3 wide) |
| Frieze windows | eave -3.5 .. -2.35 |
| Forbes range | string course 9.6-10.0; arched windows 11.2-15.8; pilasters 10.0-16.9; architrave 16.9-17.5; frieze 17.5-18.7; cornice 18.9-20.2 (0.85 projection); attic to 24.55 with a coping |
| Portico | base / loggia floor 8.0; balustrade 8.0-9.1; columns 9.2-17.8 (Ø 0.86, 10 diameters); architrave 17.8-18.5; frieze 18.5-19.4; cornice 19.4-20.2 (0.5 past the piers); attic balustrade 20.45-21.75; attic to 22.3 |
| Doorways | sill 2.81, the top of five 0.16 m steps from grade 2.01; 2.6 wide, springing 6.2 |

### Massing edits (made in `facades.py`; the top surface and the lidar fit are unchanged)

- `M_Portico_Roof` (17.8-20.2) is split into:
  - `M_Portico_Entab`: v 3.5-9.8, 17.8-19.4, flush with the piers.
  - `M_Portico_Roof`: the cornice, v 3.5-10.3, 19.4-20.2.
- `M_Portico_Base` is the base storey between the piers, up to 8.0. It sits under the roof slab, so the lidar's
  under-roof returns at 3-17 come from the open loggia above it.
- `M_Front_WBay` is the projecting west end bay: u -483.5..-479, v -6.65..-4.7, to 20.2.
- `M_Statue_W/E` (the sculpture groups on the piers) now use `MAT_DarkBronze`.

### Collections

| Collection | Contents | Collides |
|---|---|---|
| `_FACADE_N/E/S/W` | cornices, courses, water tables, pilasters, the portico base relief, steps, pedestals, loggia balustrade and pedestals, 6 linked columns (`F_Column_1..6`, one mesh) | yes |
| `_WINDOW_DETAIL` | 77 arched, 76 ground-storey, 72 frieze and 21 raised-basement windows on the generic wings; 9 + 2 + 3 blind arches on Forbes; 3 doorways; 3 loggia niches | no |
| `_STONE_DETAIL` | rustication joints, balusters, sunk panels, modillion shadow bands, pilaster flutes, the two seated figures (plain blocks: chair, torso, knees, head) | no |
| `_ROOFS` (`F_RoofGlazing`) | 384 glazing strips (1.15 m wide on a 1.75 m pitch, running down the slope); the lantern clerestory glazing with bars; the dinosaur-hall monitor glazing | no |
| `_SIGN_DETAIL` | the four signs below | no |

**Signs:**

| Sign | Text |
|---|---|
| `SIGN_1` | `FRANKLIN      BRAMANTE      PHIDIAS` (portico frieze) |
| `SIGN_2` | `DARWIN` (east pier) |
| `SIGN_3` | `ICTINVS` (west pier) |
| `SIGN_4` | a `(...)` note for the range frieze inscription (not legible) |

A roman, carved style in `data/signs.json` would suit them. That is a shared file, so it is left to the integrate step.

**Exposure rule:** an element is placed only if its sample points, 0.6 m out from the wall, are:
- outside every massing volume (ray parity),
- above grade,
- and either outside the abutting heroes' plans (`carnegie_music_hall`, `carnegie_library_oakland`,
  `carnegie_museum_of_art` `src/_plan.json`) or higher than the lidar DSM there. So a wall above a lower neighbour roof
  still gets its cornice.

The party walls are left blank for the neighbour lanes. Cross wing A's east end is blank as well: the Art museum's
`M_Gallery_S` (DSM 18.8-20.7) covers it.

**Materials (7; at most 8 after pack):**

| Material | Note |
|---|---|
| `MAT_Sandstone` | |
| `MAT_MetalRoof` | |
| `MAT_RoofMembrane` | |
| `MAT_GlassDark` | shared |
| `MAT_DarkBronze` | shared |
| `MAT_Joint` | shared |
| `MAT_SkylightGlassGrey` | new, (0.66, 0.70, 0.73): pale panes that read against the 0.42 metal |

`MAT_SkylightGlass` is not reused because other heroes give it different colours: near-white (0.78, 0.82, 0.85) on most,
and dark (0.20, 0.26, 0.30) on the Library.

### Checks

`hero.mjs stats`:

| Metric | Value | Budget |
|---|---|---|
| Triangles | 25,154 | 60k |
| Objects | 70 | |
| Materials | 7 | |
| SHADOW | 818 | 3,000 |
| COLLIDER | 14,879 | 16,000 (close to the limit) |

The `glassNaming` and `signs` checks are ok.

`hero.mjs verify`:

| Metric | Value | Massing pass |
|---|---|---|
| `roof_residual_median_abs` | 0.080 | 0.081 |
| `roof_residual_p95_abs` | 0.345 | 0.384 |
| `roof_bias_median` | 0.028 | |
| `cells_model_only_beyond_1m` | 0 | |
| `iou_lidar_tolerant` | 0.9031 | 0.8875 |
| `iou_lidar` | 0.855 | |
| `iou_osm` | 0.908 | |

The IoU rose because the cornices and the west end bay now fill the edge cells. With the waiver below: `ok` true,
`gate_missed` []. `src/iou_cells.py` reproduces the IoU (0.9032) and attributes all 1257 lidar-only cells.
**Waiver text (updated by the export pass after its fixes; see REVIEW.md "Fixes after review"):**

```
node scripts/hero.mjs verify carnegie_natural_history --accept-iou "All 1256 lidar-only cells lie outside the model and are not museum structure (src/iou_cells.py, same masks, attributes 1255): 318 the abutting Carnegie Music Hall, 440 the abutting Carnegie Library, 54 the Carnegie Museum of Art hero, 6 Alcohol House (all separate OSM ways), 165 the 8.6 m clipped hedge of pleached trees in front of the west Forbes range and the portico surroundings outside the outline, 228 trees and shrubs, 44 other (mostly a 25 m tree canopy at the SW corner). 0 model-only cells; roof residual median 0.08 m, p95 0.35 m."
```

### Comparison renders (`renders/facades/`, EEVEE, eye 1.6 m over `REF_terrain`)

| Render | Compared with | Result |
|---|---|---|
| `sv_portico165` | Street View pano at u -422.5 v +26, heading 165 | The doorways, balustrade, columns, niches, piers and pedestals line up |
| `sv_portico225` | the same pano, heading 225 (the range) | |
| `sv_portico140` | the same pano, heading 140 (columns and pier) | |
| `g3d_south` | the Google 3D south oblique | The apse tiers and the south wing's three window rows match |
| `g3d_east` | the Google 3D east oblique | |
| `air_north`, `air_west` | | Overview checks |

### Open points / uncertainties

1. **Seated bronze figures:** the two on the pedestals are block stand-ins, and their identities are not confirmed.
   The sculpture groups on the piers are the massing boxes (dark).
2. **Hidden faces:** the ground storey of the west range and the short face east of the pavilion (u -407..-399) are hidden
   by the hedge and trees in every pano. The same order is assumed: rectangular windows, then arched windows.
3. **Generic wings:**
   - Bay spacing is 4.6 m on each massing edge, not counted window by window.
   - The window counts on the south wing and the apse match the Google 3D oblique.
   - The court faces (west court, east court with Alcohol House) were not checked closely.
4. **Entrances:** no other entrance is modelled. There is probably a south door in the apse drum (a dark opening at grade
   in Google 3D) and staff doors in the courts.
5. **Range frieze:** the inscription is not drawn (a note), because most of it is not legible.
6. **Collider:** 14.9k of 16k, so later additions should go into `*_DETAIL` collections.

## Export pass (Dec 2026)

The review fixes are listed in REVIEW.md under "Fixes after review". In short:
- portico doorways without the stone panel behind them;
- cross wing A glazed;
- wing B2's east court face redone (blind panels, alternating arches, larger frieze windows, the at-grade "Portal Entry" under a dark canopy, `SIGN_5`);
- `MAT_RoofRust` on the dinosaur block, and pale monitor tops;
- 16-sided plain turrets with small stair windows;
- low-poly seated bronzes;
- monitors start on the base roof.

Now 8 materials, 24,493 triangles, COLLIDER 14,893 / 16,000. Any further additions must go into no-collide collections.
For integration: the Music Hall's foyer hip should use `MAT_SkylightGlassGrey` so the Forbes roof glazing matches across the party line.
