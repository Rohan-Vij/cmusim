# Pittsburgh Athletic Association: massing notes (pass 1)

OSM way/220387395, slug `pittsburgh_athletic_association`, collection `PITTSBURGH_ATHLETIC_ASSOCIATION`.
4215 Fifth Ave (Street View labels the entrance 4213 Fifth Ave). This is the PAA clubhouse, not a CMU building (`cmu:false`).
Venetian Renaissance palazzo by Benno Janssen (Janssen & Abbott), built 1909-1911, NRHP 1978 (NRIS 78002338).
The Post-Gazette (2021) calls it six storeys: five above the street plus the attic frieze storey. OSM gives 5 levels.

## Frame and scripts

- Grid G: rotated +43.45 deg CCW from world. `x = u cos - v sin`, `y = u sin + v cos`. u runs along Fifth Ave toward
  the NE (Lytton Ave), v runs across the block toward the NW (the back, facing the Oaklander Hotel). At 43.45 deg the
  eave lines stay flat to < 0.1 m (OSM is at ~43.8 deg).
- `src/massing.py` is re-runnable. It rebuilds `PITTSBURGH_ATHLETIC_ASSOCIATION_MASSING`, runs the lidar check and
  saves the file. Every number in it carries its measurement in a comment.
- Probes, all run from `pipeline/` with `uv run python ../blender/reference/pittsburgh_athletic_association/src/<x>.py`:
  - `lidar_probe.py` writes `src/_pts.npy` and `dsm.png`.
  - `grid.py TH cell u0 u1 v0 v1 [pct] [dec]` prints a percentile-z grid in G.
  - `fit_edges.py` gives edge extents.
  - `cells.py '[[x,y],...]'` converts world xy to G.
  - `src/lidar_only.py` (Blender, read-only) sorts verify's lidar-only cells into classes.

## Site

- SE long side (60 m) is the front on Fifth Ave. SW short side (31 m) faces Bigelow Blvd, NE short side faces Lytton
  Ave. The NW back is 1 m from the Oaklander Hotel podium (way/864276926, OSM edge at v 543.9, podium roof z 18-20).
- Ground falls toward the Fifth/Bigelow corner. DEM: 6.1 at the S corner, 6.3-6.8 along Fifth, 7.5 at mid-SW,
  8.5 at the N corner (Lytton, back).
- Fifth Ave front: there is a raised entrance terrace / areaway strip along the whole front, with low walls or a
  balustrade 1.1-1.8 m above the sidewalk (lidar v 506-508). A central flight of steps climbs to the arched main door
  (Street View Oct 2024, Google 3D). The SW end (Bigelow) has a sunken areaway with walls or railings. These are not in
  the massing; the facade pass should model them.

## Measured lines (grid G)

| element | value | evidence |
|---|---|---|
| wall face SE / SW / NE / NW | v 510.55 / u -593.00 / u -534.55 / v 539.90 | outermost wall returns z 11-29, p1/p99 |
| cornice eave (outer edge) SE / SW / NE / NW | v 509.45 / u -594.10 / u -533.40 / v 541.00 | roof points z 29.6-30.2, p1 per slice |
| cornice projection | 1.05-1.15 m on every side | |
| cornice top | 30.0 (crown 29.8-29.9 at the eave) | points v 509.5-510.3 |
| cornice bottom | 28.4 (estimate, no soffit returns) | |
| belt entablature with the inscription | top 19.2-19.3, projects to v 509.8 (~0.75 m) | points z 19-21 |
| hip roof (red clay tile) | slope 0.658 (33.3 deg) on all 4 sides; starts 0.58 m inside the eave at 30.0; ridge / curb 34.95 at 8.10 m inside the eave | plane fits, rms 0.03-0.04 m |
| sunken deck behind the front ridge | u -585.6..-542.1, v 518.5..526.7, z 33.9 | points p50 33.91 |
| rear light slots | u -582.0..-580.2 and -548.6..-545.7, v 538.7..541.9; low roof at 19.0 | DSM 18.8-19.3 |
| rear service wing | u -580.2..-548.6, v 531.7..542.9, flat roof 36.1 | p50 36.08; wall returns z 13-37 at v 542.0 |
| penthouse | u -576.9..-551.3, v 526.4..540.8; eaves 40.5, low gable ridge 41.9 along u at v 533.5 | DSM 40.6 / 41.8-41.9 |
| side tiers | W u -582.8..-576.6 and E u -551.3..-544.8, v 527-531.7 at 38.8; steps to v 533.7 at 37.1; shelves to v 538.4 at 35.3 | p90 grid |
| penthouse front heads | FrontE u -562.1..-555.9, v 520.8..526.6 at 40.9; FrontW at 40.7; FrontLow 37.0 | p90 grid |
| rooftop units | A/B u -555.2..-546.8 at 36.5, with a real 1 m gap at v 522-523; C/C2/D at 35.8-35.9; E at 35.6 | p90 grid |

World corners of the wall line:

| corner | world x, y |
|---|---|
| S (SW x SE) | -781.62, -37.17 |
| E (NE x SE) | -739.19, 3.03 |
| N (NE x NW) | -759.37, 24.33 |
| W (SW x NW) | -801.80, -15.86 |

Front centre and main door: about (-760.41, -17.08), i.e. u -563.8 on v 510.55. Penthouse centre: (-776.49, -0.56).

## Massing objects (`PITTSBURGH_ATHLETIC_ASSOCIATION_MASSING`, 23 objects, 368 tris)

| object | what it is |
|---|---|
| `M_Body` | wall line, from the ground (DEM min - 1) up to 28.4. The plan is notched at the two rear slots. |
| `M_Cornice` | eave outline, 28.4-30.0. Also notched at the slots. |
| `M_HipRoof` | frustum from 30.0 to the ridge curb at 34.95, with the sunken deck well (walls and floor `MAT_RoofMembrane`). The slots are cut out with a boolean. Tile faces are `MAT_RoofTileRed`. |
| `M_SlotW`, `M_SlotE` | low roofs at 19.0 in the rear light slots |
| `M_RearWing` | 36.1, cream |
| `M_TierW*`, `M_TierE*` | the 38.8 tiers, the 37.1 steps and the 35.3 shelves flanking the penthouse |
| `M_Penthouse` | gable box, cream walls, membrane roof |
| `M_PH_FrontE`, `M_PH_FrontW`, `M_PH_FrontW2`, `M_PH_FrontLow` | stair and elevator heads |
| `M_RoofUnit_A`..`E` | mechanical units, `MAT_MetalPanel` |

Materials, all shared names:

- `MAT_Limestone`: pale stone / terracotta walls and cornice
- `MAT_RoofTileRed`
- `MAT_RoofMembrane`
- `MAT_PaintedMasonry`: cream penthouse and rear wing
- `MAT_MetalPanel`

## Facade notes (Street View Oct 2024 + Google 3D obliques from 8 headings)

- **Material:** pale grey-white stone or terracotta throughout. The street fronts have no brick. The penthouse and the
  rear wing are plainer, cream-painted masonry with simple punched windows.
- **Fifth Ave front (SE), about 11 bays, symmetrical about the arched main door:**
  - Ground floor: round-arched windows between pilasters. Each arch is glazed with a fanlight. The main door is a
    larger round arch at the centre bay, reached by steps from the terrace.
  - Floor 2: rectangular windows with small iron balconettes, set in the lower giant order. That order is paired
    Corinthian pilasters spanning floors 1-2, with roundels or medallions over the ground-floor arches.
  - Belt entablature at 19.2 (top). Its frieze carries the incised inscription "PITTSBURGH ATHLETIC ASSOCIATION",
    which is legible in Street View. Make it a `SIGN_*` panel with font `roman`, effect `carved`.
  - Floors 3-4: an upper order of paired Corinthian pilasters with pedimented / rectangular windows in pairs.
  - Attic: a frieze storey of small square windows between garlands (floor 5), under the deep modillion cornice
    (28.4-30.0).
- **SW (Bigelow) and NE (Lytton) ends:** same orders, 5 bays.
- **Back (NW):** plain, faces the Oaklander. It is barely visible from anywhere.
- **Roof:** red clay tile hip on all four sides with light ridge caps. A pale membrane deck and the cream penthouse
  cluster sit behind it. Rooftop units are on the deck.

Floor heights, derived:

| floor | z | height above the Fifth Ave sidewalk (~6.4) |
|---|---|---|
| ground | ~6.4-12.8 | |
| floor 2 | to the belt at ~17.5-19.3 | |
| floors 3-4 | 19.3-~26.5 | |
| attic frieze | ~26.5-28.4 | |
| cornice | 28.4-30.0 | 23.6 m to the cornice top |

## Uncertainties

- The cornice bottom (28.4) and the floor splits are estimates from Street View proportions. Lidar gives only the top
  surfaces and some wall returns.
- The rear (NW) elevation and the slots are only visible from the air. Their low roofs (19.0) come from DSM cells only.
- The facade material, stone vs white glazed terracotta, is not confirmed by the sources found. Both read the same
  pale grey-white.
- The rear wing's back wall is at v 542.0 (wall returns), with coping to ~v 542.9-543.2. The massing uses 542.9.

## Lidar check (`hero/verify.json`)

| metric | value | target |
|---|---|---|
| roof_residual_median_abs | 0.12 | ≤ 0.15 ✓ |
| roof_residual_p95_abs | 0.47 | ≤ 1.0 ✓ |
| cells_model_only_beyond_1m | 0 | 0 ✓ |
| iou_lidar_tolerant | 0.9313 | ≥ 0.97 ✗ (waived) |

The IoU waiver is recorded in `verify.json` (`iou_waiver`). All 161 lidar-only cells lie outside the building:

| cells | what they are |
|---|---|
| 103 | Oaklander Hotel podium and porte-cochère, z 18-20 |
| 41 | vehicles, the bus shelter and areaway rail on the Bigelow Blvd kerb, 2.6-5.7 m |
| 12 | street trees and lamp standards on Fifth Ave and Lytton Ave |
| 5 | the 1 m gap behind the rear wing |

Without those cells the IoU is about 0.99.

The remaining worst roof cells are DSM smear across real gaps under 1 m: the gap between units A and B at v 522-523
(point p90 34.0 there) and the edge of a penthouse head.

## Sources

- Wikipedia, "Pittsburgh Athletic Association" (architect, dates, style).
- NPS NRHP NRIS 78002338.
- Pittsburgh Post-Gazette 2021-04-27 (six-storey building on Fifth Ave).
- Google Street View Oct 2024 and Google Maps 3D, used as reference only (not saved or traced).
- USGS 3DEP 2024 lidar (`ref.json`).

## Facades (pass 2)

`src/facades.py` is re-runnable. It runs `massing.py` in-process with no save or verify, insets `M_Body` by WT = 0.3 m
on the SE, SW and NE faces, then builds stone skins (w 0..0.3) back out to the measured wall line. Every opening is a
real 0.3 m reveal, and glass sits on the massing plane. The NW back, against the Oaklander, stays as the massing.
Collections are `_FACADE_SE`, `_FACADE_SW` and `_FACADE_NE`, which collide (skins, columns, pedestals, steps,
landings, planters). `_ROOFS` holds the penthouse glazing. `_WINDOW_DETAIL`, `_TRIM_DETAIL` and `_ROOF_DETAIL` have
`cm_collide = 0`. The inscription panel is `SIGN_1`. Model: 54,640 triangles; collider 11,780; shadow 368. Materials: 9 (`MAT_Limestone`, `MAT_Glass`, `MAT_DarkBronze`, `MAT_TrimWhite`, `MAT_Mulch` + the massing set).

Comparison renders (workbench, eye 1.6 m over `REF_terrain`) are in `renders/facades/`: `fifth.png`, `door.png`, `bigelow2.png`, `lytton.png` and `corner_s.png`, each matching a Street View position.

Sources: Street View Oct 2024 (Fifth Ave head-on at the door, two Lytton-end obliques, the frieze at the NE corner),
Nov 2024 (Bigelow head-on, the Fifth x Bigelow corner) and Sep 2022 (Lytton head-on).

### Bay system (all three street faces)

- A plain corner pier on each corner, carrying a flat pilaster strip. Paired engaged Corinthian columns start with the
  first pair centred 2.0 m in from each corner.
- Fifth Ave: 11 bays at a 4.95 m pitch (12 pairs). Bigelow and Lytton: 5 bays at a 5.07 m pitch (6 pairs). Street
  View confirms 11 on Fifth and 5 on each end.
- Lower order (ground floor + floor 2): columns r 0.36 on pedestals FL 7.65..8.9, shafts to 16.9, capitals 16.9-17.6.
- Belt entablature: architrave 17.6-17.95, frieze 17.95-18.75, dentils, cornice crown to 19.25, projecting 0.75 (the
  lidar edge at v 509.8).
- Upper order (floors 3-4): stylobate 19.25-19.85, columns r 0.30 to 25.2, capitals to 25.85, architrave to 26.2.
- Attic frieze 26.2-28.4: a square window over each bay and a garland panel over each pair, then dentils 28.03-28.25.
  Modillions under the massing cornice slab (28.4-30.0).
- Each bay:
  - ground floor: a round-arched window, sill 8.9 (springing 11.9, crown 13.2, 2.6 m wide), bronze frame with 3 lights,
    2 transoms, a radial fanlight, archivolt, keystone and imposts, and two roundels in the spandrels
  - floor 2: a 1.6 x 2.3 casement (14.45-16.75) with an iron balconette on a stone slab, flanked by carved panels
  - floors 3 and 4: 1.5 m casements, F3 20.0-21.7 with an eared architrave and a hood cornice, F4 22.6-24.3
  - attic: a 1.1 x 1.1 window, 26.55-27.65.
- Floor heights are scaled from Street View between the lidar anchors (belt top 19.25, cornice 28.4-30, landing 7.65).

### Inscription (`SIGN_1`)

The belt frieze on Fifth Ave carries, in spaced incised roman capitals:
"PITTSBVRGH ATHLETIC ASSOCIATION FOVNDED ANNO DOMINI MCMVIII".

- MCMVIII is read clearly at the NE corner (Street View Oct 2024) and matches the club's 1908 founding (Wikipedia).
- "FOVNDED" with a V reads that way in the centre view.
- PITTSBVRGH is assumed to use the same V-for-U and is not individually legible. If a closer photo shows a U, correct it.
- The panel is s 1.2..57.25 (55 m), on the frieze face at w 0.70, z 18.01-18.61 (under the dentils), in `MAT_Limestone`.
- Suggested `data/signs.json` entry for the integrator (this lane does not edit shared files):
  `"pittsburgh_athletic_association": { "SIGN_1": { "style": { "font": "roman", "colour": "#cfcabd",
  "background": "#cdc8bb", "align": "center", "size": 0.5, "effect": "carved", "tracking": 1.3 }, "source":
  "Street View Oct 2024, Fifth Ave belt frieze" } }`. The letters are widely spaced across the whole front, so
  tracking should spread the 58 characters over about 55 m.
- The Bigelow and Lytton friezes carry faint lettering that is not legible. They are left plain.

## Entrances

| entrance | faces | centre (world x, y) | sill | what is modelled |
|---|---|---|---|---|
| Main door, centre bay of Fifth Ave (u -563.78) | Fifth Ave sidewalk | (-760.40, -17.07) | 7.65 | arched portal with a bronze double door, glazed leaves, a transom bar and a radial fanlight; carved cartouche with two reclining figures over the arch; landing 1.2 m deep; 8 risers of 0.174 x 0.33 tread down to the sidewalk (6.26) at v 507.04. The top 4 treads are 4.4 m wide between two stone cheek blocks (top 7.77) carrying 4 lamp standards. The bottom 3 treads are 14 m wide. Centre iron handrail. |
| Lytton Ave side door, 2nd bay from Fifth (v 520.16) | Lytton Ave sidewalk (climbing NW) | (-745.79, 10.00) | 8.62 | arched portal and double door; stone landing 4 x 2 m, flush with the sidewalk at its north end (DEM 8.6), stone balustrade on its front and south sides (grade drops to 7.96); dark metal canopy on tie rods; two wall lanterns |
| Bigelow Blvd side door, 2nd bay from the back (v 530.30) | the Bigelow terrace | (-795.20, -22.84) | 7.65 | arched portal and double door; landing 5.2 x 3 m at terrace level 7.65 (DEM 7.5-7.6) |
| Service / loading | the NW back, against the Oaklander | not seen | | not modelled: no door is visible from any street |

The Fifth Ave front has planters on both sides of the stair, out to the stair-foot line (v 507.04). The stone front wall
is 0.75 m over the local sidewalk and stepped every ~6 m to follow the grade, with a soil fill (`MAT_Mulch`) 0.12 below
the coping. End walls sit at both building corners.

## Landscape hand-off

- **Fifth Ave hedges:** a clipped hedge row in both planters, top ~7.7-7.9 (lidar v 506-507), u -594..-572 and
  u -556..-535. The planter boxes are modelled, the plants are not.
- **SW (Fifth x Bigelow) corner:** the hedge planter continues past the building corner to about u -601 (world ≈
  (-784.8, -45.5)), up to the Bigelow terrace wall. There are lamp standards on pedestals at the corner (lidar
  u -600..-599, v 506).
- **Bigelow terrace:**
  - a raised stone terrace at ~7.65 from the SW wall out to a retaining wall at u ≈ -602.8 (world line
    (-790.1, -42.5) → (-809.7, -21.8)), 1-1.5 m over the Bigelow sidewalk at the south end
  - an iron railing on the wall (lidar z 8.7, u -603, v 513-526) and across the south end at v 512.5, u -603..-598
  - a ramp or step at the NW end, where the sidewalk rises to 7.4 (v 538-541)
  - free-standing lamp posts on the terrace
  - this pass models only the 3 m landing at the door.
- **Fifth Ave sidewalk:** lamp standards on the planter line, east of the stair (lidar points z ~9 at u -552, -545,
  -539 and -533, v 506).
- **Lytton Ave:** a planting bed and young trees along the NE face (in Street View, Sep 2022), and the sidewalk climbing
  from 7.2 at Fifth to 8.6 at v 522.

### Rooftop

- Ridge rolls run on the 4 hips (30.0 → 34.95) and as a coping around the ridge curb, with a crown lip along the
  cornice top on SE, NE and SW.
- The penthouse has punched windows (37.6-39.3): 4 on its SE face, 8 on its NW face above the rear-wing roof, and 2 on
  the front stair head.

### Lidar check after facades

`hero.mjs verify --accept-iou` (same waiver):

| metric | value |
|---|---|
| roof_residual_median_abs | 0.12 |
| roof_residual_p95_abs | 0.47 |
| cells_model_only_beyond_1m | 0 |
| iou_lidar_tolerant | 0.9317 (was 0.9313) |
| cells_lidar_only_beyond_1m | 160 |
| model_max_z | 41.9 |

There is no regression.

### Open points

- The facade material (stone vs white glazed terracotta) is still unconfirmed. Wikipedia says "stone and terra cotta".
  `MAT_Limestone` is used throughout.
- The columns are modelled as engaged half-columns (8 sides). Street View shading suggests round shafts in both
  orders.
- Interior floor levels are unknown. The Lytton door (8.62) sits higher than the Fifth Ave door (7.65), so the
  interior probably has steps.
- The back (NW) elevation and the light slots are left as massing. They are invisible from the street.
