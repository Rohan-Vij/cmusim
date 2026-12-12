# Pittsburgh Public Schools Administration Building (`pps_admin_building`): massing notes

OSM relation/2311531 (multipolygon: outer ring + courtyard hole), 341 S Bellefield Ave, Oakland. Not CMU (`cmu:false`).
Built as the Pittsburgh Board of Public Education administration building; under construction in September 1927
(Historic Pittsburgh photo, Hall & Williams Studio, 23 Sep 1927). Italian Renaissance palazzo: four limestone wings
round a closed courtyard under red clay-tile hipped roofs. The architect is not confirmed by any source found (to check).
OSM tags: `building=public`, `building:levels=5`, `roof:shape=flat` (wrong: the lidar shows hipped roofs on every wing).

Sources (reference only, nothing traced or saved): USGS 3DEP 2024 lidar (`ref.json`); Google Maps 3D obliques from
8 headings + top-down; Street View on S Bellefield Ave (Dec 2024) and S Dithridge St (Nov 2024);
https://historicpittsburgh.org/islandora/object/pitt:MSP285.B004.F10.I08 (1927 construction photo).

## Frames

- World W: X east, Y north, Z = NAVD88 - 272 m.
- Grid G (used in `src/massing.py`): origin (-445, -35), rotated +5.5 deg CCW. `x = -445 + u cos5.5 - v sin5.5`,
  `y = -35 + u sin5.5 + v cos5.5`. u runs east along Filmore St, v north along S Dithridge St.
- Wing-local (t, d): t along the wing's reference line from its start corner, d inward from the outer eave.

## Plan (world xy; corners in order SW, SE, NE, NW)

A trapezoid. N (Filmore St) and E (S Dithridge St) are square to each other. W follows S Bellefield Ave (13.5 deg off the
E wing). S (Forbes Ave lawn side) is 1.2 deg off square, parallel to world X.

| ring | SW | SE | NE | NW |
|---|---|---|---|---|
| outer eave | (-443.28, -82.13) | (-412.66, -75.43) | (-420.92, 10.85) | (-473.64, 5.64) |
| outer wall face | (-442.92, -81.49) | (-413.26, -75.00) | (-421.42, 10.25) | (-472.89, 5.16) |
| ridge (hips/valleys meet) | (-440.39, -75.84) | (-417.83, -71.06) | (-425.20, 5.63) | (-467.23, 1.53) |
| courtyard wall face | (-437.85, -70.25) | (-422.42, -67.08) | (-428.98, 1.03) | (-461.55, -2.11) |
| courtyard eave | (-437.49, -69.61) | (-423.01, -66.64) | (-429.47, 0.43) | (-460.80, -2.59) |

Outer wall lengths: S 30.4 m, E 85.6 m, N 51.7 m, W (Bellefield front) 91.7 m.
Wing widths at the eaves: N 9.52, E 9.55, W 9.4-9.5, S 10.9-11.1 m (fit residuals 0.03-0.06 m per 2 m slice).

## Heights

- Eave edge 22.40 (raw p50 22.34-22.38, +0.05; see below). Soffit / wall top 22.00 (cornice band: not
  resolvable, ~0.35 m fascia). Eave overhang 0.55 m beyond the wall face on all sides: N wall returns p50 v 42.65 vs
  eave 43.27, E 27.85 vs 28.34, W 0.5-0.6 m.
- Main ridge 24.63 on every wing (slope-plane intercepts 24.57-24.61, +0.05). Pitch 0.50 (26.6 deg) on N/E/W, 0.43 on S.
- Both levels were raised 0.05 because the raw returns sat a median 0.067 m above the first build (`src/raw_residual.py`).
  Now: main roof median |raw - model| 0.07 m, p95 0.18 m; pavilions 0.04 m.
- Ground outside the walls (DEM): W (Bellefield) falls from 4.6 at the N end to 2.3 at the S end; N (Filmore) 6.5 at
  the W end to 4.8 at the E end; E (Dithridge) rises from 3.9 at the S end to 6.7 at the N end; S (Forbes side) 2.3-3.7.
  The building stands on ground that falls ~4 m from the NE (Filmore/Dithridge) to the SW (Bellefield/Forbes) corner.
  Eave is ~16 m above the NE corner ground and ~20 m above the SW corner ground: the rusticated base grows a storey
  toward the south and west. Massing walls go down to 1.32 (lowest ground minus 1 m).

## Elements in `PPS_ADMIN_BUILDING_MASSING`

| object | what | numbers |
|---|---|---|
| `M_Wing_S/E/N/W` | mitred wall prisms between the outer and courtyard wall faces | z 1.32 .. 22.00 |
| `M_Roof_S/E/N/W` | hipped ring roof, one closed solid per wing (soffit, fascias, two slopes, mitre ends) | 22.00 / 22.40 / 24.63, `MAT_RoofTileRed` slopes |
| `M_Pavilion_E` | raised hipped block on the courtyard half of the E wing (Dithridge), ridge along the wing | E wing t 41.0..53.6, d 4.85..9.60; world corners (-421.29,-36.23) (-422.49,-23.69) (-427.22,-24.15) (-426.02,-36.69); eave 25.75, ridge 26.88 |
| `M_Pavilion_W` | the same on the W wing (Bellefield) | W wing t 40.1..52.7, d 4.85..9.60; world (-455.96,-30.63) (-451.85,-42.54) (-447.34,-41.03) (-451.46,-29.12); eave 25.75, ridge 26.88 |
| `M_Annex` | courtyard service block filling the S end of the courtyard, wall to wall, flat roof | from the S wing to grid v -26.6; roof 18.47 (p10/50/90 18.39/18.47/18.75) |
| `M_PlantRoom` | plant room on the annex | grid u 3.0..11.5, v -33.6..-27.6, top 19.30 |
| `M_CoolingUnit_A/B` | two cooling units on the plant room | grid u 6.0..7.7 / 8.7..10.5, v -32.0..-28.4, top 23.25 |
| `M_Chimney_N_Stack` | boiler flue on the N wing, 2 x 2 m | grid u 7.40..9.50, v 38.40..40.45, top 29.25 (raw max 29.34) |
| `M_Chimney_*` (9 more) | small stacks/vents 0.6-1.2 m above the roof near the ridges | grid boxes and tops in `CHIMNEYS` in `src/massing.py` |

Pavilion profile (both identical): edge bins p50 25.81-25.93, ridge max 26.79-26.92, slope 0.48; the hip ends are
inset 2.4 m. Both sit over the inner half of the wing (main ridge to courtyard eave) and reach about 0.35 m past the
courtyard eave (lidar edge d 9.55-9.6). In the obliques they read as a raised storey with its own hip roof, light
stone walls with windows on the courtyard and roof sides. They line up with the two street entrances (below) and
probably cover the stair / entrance halls.

The courtyard (grid u -8..18, v -26..33) holds a large tree (u -8..8, v 6..22, up to z 26) and a fountain (aerial: round
basin near the courtyard centre-south, about grid (3, -20)); none of that is modelled. The courtyard interior is more than
6 m from the outer ring, so the lidar check ignores it.

## Elevations (Street View and obliques) for the facade pass

- Material: smooth light limestone ashlar, warm light grey (`MAT_Limestone`); no brick on any visible face. Roofs: red
  clay tile (`MAT_RoofTileRed`). Courtyard walls: the same light stone, plainer.
- W, S Bellefield Ave (main front, 91.7 m): rusticated base storey (deep horizontal channels) with small windows; centre
  entrance is a round-arched doorway rising into the base with glazed double doors, wall lanterns either side;
  above it a balustraded balcony with a tall window, and a carved cartouche/escutcheon over the next window. Upper
  storeys: regular rows of single sash windows, about 17-18 bays along the front, those of the piano nobile with
  cornice caps; a top row of small square attic windows directly under the cornice; deep bracketed cornice under the
  tile eave. Street View centre puts the entrance at about world (-460.0, -32.2) (W wing t-frac 0.43, ground ~4.0);
  it probably lines up with the W pavilion's centre (-451.7, -35.8 on the roof), so check it against the pavilion axis.
- E, S Dithridge St (85.6 m): same scheme. Tall rusticated base (raised basement); entrance with a triangular-pedimented
  stone surround and steps rising from the sidewalk with railings, at about world (-417.1, -34.4) (ground ~6.0), i.e.
  near the middle of the wing and under the E pavilion. Upper storeys as on Bellefield; the base windows have bracketed
  sills; the attic row has round oculus windows in places (obliques).
- N, Filmore St (51.7 m) and S, Forbes side (30.4 m): same base + three window storeys + attic. The S facade's top storey
  has round-arched windows (oblique from the south); large trees screen most of it.
- Storeys: OSM says 5 levels. Read as a rusticated base (one storey at the NE, about one and a half at the SW where the
  ground falls), three window storeys and an attic row; floor-to-floor about 3.8-4.2 m. Facade pass: check the window
  rows against the eave 22.0 and the ground on each side.

## Lidar fit (`node scripts/hero.mjs verify pps_admin_building`)

roof_residual_median_abs 0.114, p95 0.219, bias -0.112 (max-surface DSM over 0.5-pitch slopes), cells_model_only_beyond_1m 0,
model max z 29.25 vs DSM 29.28. iou_lidar_tolerant 0.7815: misses the gate and the target. All 679 lidar-only cells are
street and lawn trees 1-6 m outside the eaves (`src/iou_cells.py`): 448 multi-height canopy cells, 80 under 4 m, 126 thin
crowns 3-11 m up along Bellefield and the Forbes lawn, and the 114 cells that reach > 14 m are the south lawn canopy,
with returns from 2 to 18 m. No lidar-only cell holds a roof or wall return at eave height. Verify was run with
`--accept-iou` (reason in `hero/verify.json`); the export pass must pass the same waiver.

## Scripts (`src/`)

`lidar_probe.py` (dumps `_pts.npy`, DSM map), `fit_edges.py`, `gridmap.py` (max-z map in grid G), `walls.py` (wall
returns vs eaves), `profiles.py`, `wing_fit.py` (per-wing outer / ridge / inner line fits), `iou_cells.py` (lidar-only
cell classes), `raw_residual.py` (Blender: raw residuals and protrusion clusters), `massing.py`.

## Uncertainties

- Architect not confirmed. One firm's project page lists a 1938 "Board of Education administrative building", which is
  probably a later addition or another building; the 1927 photo fixes the main construction date.
- The S wing's courtyard eave near the SE corner may run ~0.5 m further into the courtyard (11 returns at 22.3 at grid
  u 15-19, v -33.9..-33.3).
- The annex's exact outline and the plant-room/unit shapes come from lidar only (the courtyard is not visible from
  the street).
- Entrance positions come from Street View headings (+-1.5 m along the wall).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/pps_admin_building.blend --python blender/reference/pps_admin_building/src/facades.py`.
It re-runs `massing.py` in-process with the four outer wall prisms inset 0.30 m (`WALL_O` shifted by OVERHANG + 0.30), so the
skins built here (w -0.30..0) put the wall face back on the measured line and every opening is a 0.30 m reveal. Courtyard
walls, roofs, pavilions, annex and chimneys are unchanged. Result: 27,606 triangles, 8 materials (`MAT_Limestone`,
`MAT_RoofTileRed`, `MAT_RoofMembraneDark`, `MAT_Concrete`, `MAT_MetalPanel` from the massing; `MAT_Glass`, `MAT_TrimWhite`,
`MAT_DarkBronze` added), collider 14,363 / 16k, shadow 292.

Collections: `PPS_ADMIN_BUILDING_FACADE_{W,E,N,S}` (skins, window glass/frames, doors, landings, stair, benches, plinth: these
collide), `_FACADE_COURT` (courtyard windows on the massing faces), `_ROOFS` (pavilion courtyard windows), `_WINDOW_DETAIL`
(iron balconettes, basement grilles, fanlight grille, door pulls), `_TRIM_DETAIL` (rustication courses, string course, attic
band, crown cornice, surrounds, hoods, pediments, consoles, balconies, quoins, voussoirs, cartouche, lanterns, handrails, signs),
`_ROOF_DETAIL` (ridge and hip caps, chimney caps). The three `*_DETAIL` collections carry `cm_collide = 0`.

Wall frames: s runs along each outer wall from its start corner (S from SW, E from SE, N from NE, W from NW; left to right
seen from the street), w outward from the wall face. Corners are mitred on the bisector (shear within 1 m of the corner).

### Levels (level all round; scaled from the head-on Bellefield view between the DEM door sill and the lidar eave, checked on Dithridge)

| what | z |
|---|---|
| semi-basement windows (only where the sidewalk is <= 4.55: W, S, S end of E) | 5.00-5.80, iron grilles |
| raised ground-floor windows in the rustication | 8.00-9.60 |
| rusticated base: level courses 0.60 m with 0.06 channels, smooth plinth 0.7 m following the grade | to 10.45 |
| moulded string course | 10.45-10.85 (projects 0.26) |
| piano nobile: casements 1.30 x 2.40, architraves, frieze + cornice hoods, sills on scroll consoles with a carved panel, low iron balconettes | 11.60-14.00, hood to 14.68 |
| second floor: casements 1.20 x 1.80 with architrave and sill (round-headed on the Forbes side) | 15.55-17.35 |
| attic band | 18.00-18.25 |
| attic windows 1.00 x 0.80 | 18.55-19.35 |
| crown cornice (fillet, bed moulding, corona 0.50) under the tile eave | 21.20-22.00 |

Bay axes (window columns, s in m): end bays 4.0 m from every corner have a triangular pediment over the piano-nobile window
and a balustraded stone balcony on two consoles (Street View: S end of Bellefield, both faces at the NE corner).
- W (Bellefield, 91.68): 4.0, 10.2, 15.5, 20.8, 26.1, 31.4, 36.7, **45.7 centre**, 54.7, 60.0, 65.3, 70.6, 75.9, 81.2, 87.7.
  Pitch 5.3 m, first bay 9.0 m from the centre (Street View bearings from three panoramas: 5.2-5.6 m).
- E (Dithridge, 85.64): 4.0, 10.2, ..., 36.7, **45.65 centre**, 54.7, ..., 75.9, 81.6 (the door is off-centre on Dithridge).
- N (Filmore, 51.73): 8 bays at 6.24 m (4.0 .. 47.7); the Filmore bays are visibly wider than the long sides.
- S (Forbes side, 30.37): 5 bays at 5.6 m (4.0 .. 26.4).
Centre bays (W, E): rusticated quoin strips 4.0-4.9 / 5.3 m either side of the axis from the string course to the attic band.

## Entrances

| entrance | faces | world xy (door centre on the wall face) | sill z | what is modelled |
|---|---|---|---|---|
| Main door, S Bellefield Ave | W, sidewalk | (-457.96, -38.01), s 45.68 | 3.76 | round-arched doorway (2.6 m, springing 6.76, crown 8.06) with nine voussoirs and a keystone, glazed double doors with side lights, transom bar, sign band `SIGN_1` ("Welcome to / Administration Building"), radial fanlight grille; wall lanterns either side; `SIGN_2` "341" and a bronze plaque `SIGN_3` (wording not legible: note only) left of the door; two low stone benches either side; a flush stone landing (sidewalk 3.54-3.59 at its edge, so a 0.17-0.22 m lip). Above: balcony on two big consoles, French window, segmental hood, carved cartouche, attic window |
| Side door, S Dithridge St | E, sidewalk | (-417.61, -29.55), s 45.65 | 6.78 | 5 risers of 0.16 m from the sidewalk (foot 5.98 at w 2.68, world about (-414.9, -29.3)), 1.4 m landing, stair 3.2 m wide, iron handrails both sides; stone architrave, frieze on two consoles, triangular pediment; double doors with glazed panels and a glazed transom; wall lanterns either side; short piano-nobile window over the pediment |

Both doors sit on the raised pavilions' axes (Street View bearings put them within 1.1 m). No public door was found on
Filmore St or the Forbes side. A loading / service access was not identified: the Filmore close-up shows a red-surfaced
area with hazard bollards against the N wall at about s 34 (world about (-455.5, 6.6)), probably an areaway or a service
door below the sidewalk; it is not modelled (open question).

## Landscape hand-off

- Forbes Ave side (S): a stone balustrade runs in front of the S face at grade and continues past the SW corner (Street View
  from Bellefield S end and from Forbes Ave); a low stone retaining wall edges the lawn along Forbes Ave. Lawn trees screen the
  S face.
- Bellefield (W): street trees in tree lawns between the sidewalk and the curb; the sidewalk runs to the wall (landing is flush).
- Dithridge (E): small planting beds against the base either side of the stair; street trees.
- Filmore (N): sidewalk to the wall; the red-surfaced areaway near (-455.5, 6.6) (see Entrances).
- Courtyard: large tree and round fountain basin (massing notes), not modelled.

## Facade uncertainties

- Storey levels are scaled from Street View (+-0.4 m); the rows are level all round as on the real building.
- Bay pitch on Filmore (6.24 m) comes from one close-up and the NE oblique; the long sides from three panoramas.
- Forbes side (S): 3 tall round-arched piano-nobile windows seen behind the lawn trees, 5 bays assumed (the two end bays
  keep the pedimented window + round-headed second-floor window); attic oculi between the attic rectangles from the same view.
- Rustication: 0.60 m courses with staggered vertical joints every 1.40 m (Dithridge / Filmore close-ups); the cornice is
  plain (no modillions seen).
- Courtyard windows (104) are placed at a 3.8 m pitch on the massing faces: the courtyard is not visible from the street.
- `SIGN_1` wording was read from Street View (Dec 2024); its blue panel colour would need a `data/signs.json` style
  (shared file, left to the integrate step).

## Lidar check after the facades

`hero.mjs verify --accept-iou` (same waiver): roof_residual_median_abs 0.116 (0.114 before; ridge and hip caps are sunk flush
with the lidar ridge), p95 0.219, bias -0.112, iou_lidar_tolerant 0.7819 (0.7815), cells_model_only_beyond_1m 0,
model_max_z 29.25 vs DSM 29.28, ok=true, gate_missed [], targets_missed [iou_lidar_tolerant].
Renders: `renders/f_bell.png`, `f_bell_door.png`, `f_bells.png`, `f_dith.png`, `f_ne.png`, `f_aerial.png` (eye 1.6 m over
REF_terrain at the Street View panorama positions).

## Export pass (fixes after review)

`src/facades.py` (backup of the pre-fix script: `src/facades_preexport.py.bak`):
- End bays on W / E / N: one tall window 1.40 x (11.60-16.00) on the balcony, pediment on consoles 16.18 (rise 0.65, lip
  ~17.3), no second-floor window, oval oculus 1.0 x 0.7 at z 19.0 with a ring surround and keystone; quoin strip 2.3 m
  inboard of each end-bay axis and quoins on all eight outer corner edges (string course to cornice, long/short
  alternating between the two faces). S end bays unchanged.
- Dithridge door: leaves 2.50, 4-light transom to sill + 3.20, block jambs to 12.70 through the string course (string
  course cut at the jambs), `SIGN_4` inscription panel "THE BOARD OF / PUBLIC EDUCATION / OF PITTSBURGH" at sill + 3.30..4.10,
  architrave, frieze of 5 blocks, cornice and pediment 12.70-14.6; plain garland relief panels either side; the invented
  piano-nobile window over the door is gone.
- Forbes (S) middle bays: round-headed windows 1.60 x (11.60-16.80) with archivolt, keystone, imposts and a 1.0 m
  balustrade on the string course; no second-floor windows there; 4 round attic oculi (r 0.40, z 18.95).
- Main door: sill raised to clear the DEM inside the reveal (3.947), landing + one step (risers 0.205).
- Chimney caps 0.02 proud of the stack tops (no coplanar faces).
