# 4721 Fifth Avenue (`fifth_4721`, OSM way/545283494): massing notes

CMU's University Communications & Marketing building at 4721 Fifth Ave, between Fifth Neville Apartments (6 m W) and
the Fifth and Clyde Residence Hall (8 m E). OSM's name "Campus Design and Facility Development" is outdated; the
manifest name is **4721 Fifth Avenue** (`cmu` default true).

Built 1918 for the Winchester Thurston School (girls' school), about 40 years later the Cardinal Dearden Center (a
diocesan home for retired priests), bought by CMU in 2012, renovated 2016-17 for UCM (GBBN Architects, Turner
Construction; LEED Gold; core and shell kept, an elevator added, covered bike storage and showers, reflective roof).
24,000 sq ft, three floors over a raised basement, winding stair inside. Neo-classical.

Sources: https://www.cmu.edu/cdfd/buildings/4721-fifth/index.html (CMU building page: GBBN, Turner, 2017,
24,000 sq ft, LEED Gold), https://www.cmu.edu/piper/briefs/2016/june-july/reclamation-project.html (history, three
floors, elevator, bike storage), https://www.cmu.edu/cdfd/buildings/building-list.html. Imagery (reference only):
Street View from Fifth Ave Apr 2023 (best, leaves off; Nov 2024 and Sep 2026 hide it behind lawn trees), Google Maps 3D
obliques from S, N, W and E (Dec 2026).

## Frame

Grid G is world rotated +5.49 deg CCW: `u = x cos + y sin`, `v = -x sin + y cos` (u east along Fifth Ave, v north,
away from the street). `G(u, v)` in `src/massing.py` converts back. All OSM edges are axis-aligned in G. The OSM
outline sits 0.9 m W and 1.3 m N of the lidar building on every side (the same shift as fifth_clyde); the massing uses
the lidar.

The building is set back ~25 m from the Fifth Ave curb behind a front lawn (front lawn trees and shrubs are
landscape, not this hero). Grade: 4.6 at the porch / front lawn, 4.4 along the W side, 3.7-4.0 along the E side and
the rear (DEM). Basement floor ~3.9 (assumed).

## Massing (collection `FIFTH_4721_MASSING`, `src/massing.py`, 268 tris)

| Object | Extent (grid G) | z | Source |
|---|---|---|---|
| `M_Body` | L outline: S wall v 285.32, E wall u -26.88, W wall u -52.36, N wall v 311.95; the NE corner (u > -41.90, v > 305.10) cut out for the one-storey wing | 2.72 (DEM min - 1) -> 14.61 | attic roof-edge lines (an.py edge p50) carried down: lidar can't see the walls under the cornice; Street View shows the walls plumb with the attic |
| `M_Attic` | front range full width v 285.32..292.95 + E block u -42.40..-26.88 back to v 305.10 | 14.51 -> 18.32 | roof membrane p50 18.32 (2854 returns); W face over the low roof -42.41, N face 305.10, step to the low roof 292.95 |
| `M_AtticParapet` | 0.45 m ring on the attic outline | 18.22 -> 18.78 | front parapet returns p50 18.78 (18.43-18.85) |
| `M_LowParapet` | 0.45 m ring on the low W-rear roof u -52.36..-41.90, v 292.45..311.95 (S / E parts hidden in the attic) | 14.51 -> 15.65 | rim returns 15.5-15.8 |
| `M_Cornice` | main cornice band on the L outline, 0.75 m out, 0.30 m in | 14.80 -> 15.40 | S line v 284.55 (wall 285.32), E line u -26.10 (wall -26.88), low W-rear N line 312.65 (wall 311.95), over the NE wing u -41.15; top p50 15.36 S / 15.42 E |
| `M_NEWing` | u -42.20..-26.88, v 304.80..311.95 | 2.72 -> 11.10 (S) / 10.70 (N) | one-storey rear wing, low-slope roof falling N (11.02 at v 306, 10.76 at v 308-312), no parapet |
| `M_Portico` | u -45.70..-35.19, v 281.36 -> into the wall | 13.40 -> eaves 15.40, ridge 17.10 at u -40.45 | pediment roof returns (390): eaves at -45.70 / -35.19, ridge 17.10, front 281.36; underside 13.40 assumed (entablature ~1.5 m deep in Street View) |
| `M_RoofUnit1` | u -32.6..-30.4, v 292.2..296.6 | -> 19.80 | RTU |
| `M_RoofUnit2` | u -37.6..-33.0, v 298.0..301.2 | -> 19.60 | RTU (fans to 20.4) |
| `M_RoofUnit3` | u -33.0..-30.4, v 299.4..302.6 | -> 19.60 | RTU |
| `M_RoofDuct` | u -38.0..-35.0, v 289.9..290.6 | -> 19.60 | duct / curb |
| `M_RoofHatch` | u -38.5..-34.8, v 292.6..296.4 | sloped top 19.80 (W) -> 18.90 (E) | sloped housing (skylight or hatch; looks glazed/light grey in Maps 3D) |
| `M_RearShed` | u -47.82..-40.92, v 311.75..316.68 | 2.72 -> 7.41 | one-storey flat-roofed shed against the rear wall, not in OSM (187 returns p50 7.41): probably the renovation's covered bike storage / service room |

Materials (placeholders the facade pass refines): `MAT_BuffBrick` walls, `MAT_Limestone` cornice + portico,
`MAT_RoofMembrane` (reflective, LEED), `MAT_MetalRoof` portico gable roof (grey), `MAT_MetalPanel` units + shed.

## Elevations (for the facade pass)

- **Materials**: buff / tan brick (warm, light) on every face; a rusticated sandstone / cast-stone base from grade to
  the floor 1 sill (~6.0) with a water table; white/cream painted main cornice with dentils and a deep soffit; a
  thin coping / cornice at the attic parapet (18.8); stone sills and lintels; dark (black/bronze) window sashes;
  basement window openings partly filled with louvres / grilles (mechanical intakes) on the front.
- **Storeys** (assumed from Street View proportions and lidar levels): basement 3.9 (windows half above grade),
  floor 1 ~6.0 (porch level, tall windows ~6.8-9.4), floor 2 ~10.3 (windows ~11.0-13.6), main cornice 14.80-15.40,
  floor 3 / attic ~15.0 (windows above the cornice ~15.8-17.6), roof 18.32, parapet 18.78. The W-rear block stops at
  the main cornice (roof 14.61); the NE wing is one storey over the basement (roof 10.7-11.1).
- **S face (Fifth Ave)**: symmetric, 7 bays: 2 bays W of the portico, 3 behind it, 2 E. Punched single windows in
  every bay on every storey; on floor 2 the first bay E of the portico has a three-light **oriel bay window** on
  brackets (the W side has a plain window). **Portico** (u -45.70..-35.19, ~4 m deep): four smooth Tuscan / Doric
  columns on plinths spanning floors 1-2, an entablature with a triglyph frieze (dark blue-grey band with light
  triglyphs in Street View), a pediment with a plain tympanum and raking cornices; the pediment apex rises into the
  attic band (17.1) and hides the middle attic windows. Under it the porch (~6.0) with the **main entrance** (a
  black double door with a transom, centre bay), stone cheek walls / plinths and a flight of ~8 steps down to the
  front walk (4.6) with metal handrails; the porch front at about v 281.4.
  A small brick chimney shows behind the pediment in Street View (lidar: nothing over 19.6 there, so a short stack).
- **E face** (faces the Fifth and Clyde plaza, 8 m away): ~6 bays of punched windows on basement, floor 1, floor 2
  and attic; a projecting **bay window** on floor 1 toward the middle (Maps 3D); the main cornice returns along the
  whole E face (to v 305.1), then the NE wing's E wall continues at u -26.88 to the rear.
- **W face** (6 m from Fifth Neville, mostly hidden): same brick, punched windows, main cornice; the W-rear part
  ends at the cornice with the low-roof parapet.
- **Rear (N)**: the NE one-storey wing (windows on floor 1, low-slope membrane roof); the W-rear block's two-storey N
  face with the cornice; the rear shed against it; a rear driveway / parking court N of the building (Clyde St side).
- **Roofs**: attic roof light reflective membrane with the RTUs above; the W-rear low roof (14.61) is a roof terrace
  with a metal railing (lidar line of 15.5 returns at u ~-50.3 running v 294-310, plus 16.5-17.0 returns at
  u -47..-44.5, v 293-297 against the attic N wall: a stair / exhaust housing or the chimney base), facade pass
  to place both.

## Lidar check

`node scripts/hero.mjs verify fifth_4721 --accept-iou "<reason>"`: roof median 0.08 m, p95 0.84 m,
`iou_lidar_tolerant` 0.7858, 250 lidar-only cells, **0 model-only cells**. Every lidar-only cell is vegetation
outside the walls (src/iou_cells.py map, src/_lidar_only.json): 107 front-lawn trees and planting S of the portico
(2.6-9.4 m above grade), 80 tree crowns NW between this building and Fifth Neville (to 16 m), 24 a tree N of the rear,
22 a 2.5 m shrub strip along the W wall (u -55.8..-53.0, v 284-300; per-cell z std 0.2-0.5 m and medians varying
6.1-8.1, i.e. clipped shrubs, not a flat canopy), 17 low shrubs E. The waiver is recorded in `hero/verify.json`; the
export pass must pass the same `--accept-iou` reason again. The p95 0.84 m comes from DSM smear at the RTU edges.

## Not modelled

- Front lawn, walks, planting, trees, the CMU blue emergency phone pole (landscape).
- The shrub strip W of the building and the trees around it.
- Porch, steps, columns, rails, windows, oriels (facade pass).

## Uncertainties

- Wall planes under the cornice are taken from the attic edges (lidar can't see them); Street View shows no step.
- Floor levels are estimates (no drawings found).
- `M_RearShed` use and material (bike storage per the 2016 article; metal / brick unknown, seen only from above).
- The NE wing's roof is a low slope draining N per the lidar; the imagery shows a dark membrane.

## Facades (`src/facades.py`, re-execs massing.py, then verify + save)

10,102 triangles in total (massing 268, S 1,818, E 700, N 794, W 904, roofs 48, trim detail 5,558, sign 12). There are 43
objects and 7 materials: the massing's five, plus `MAT_GlassDark` and `MAT_DarkBronze` (both shared names). One of the 8
material slots is still free. Shadow proxy 268 tris, collider 4,863. `hero.mjs verify` (same waiver, 242 lidar-only
cells now): `iou_lidar_tolerant` 0.7926 (was 0.7858), `iou_lidar` 0.7044, median 0.08 m, p95 0.84 m, 0 model-only cells.

**Method.** This follows fifth_neville. Every exposed wall gets a skin 0.18 m proud of the massing wall, with punched
openings and 0.15 m reveals back to the glass. The skin is a limestone base 0.04 proud from below grade up to the
water table (6.02-6.22, with a cap), and buff brick above it. The massing stays the shadow and collider source. Walls:
- S
- E (to v 305.10), then the E wing below its roof
- N wing and N rear
- W (attic part) and W rear
- the upper faces over the NE wing roof (attic N and the W-rear block's E face)
- the attic faces over the low terrace roof (step N face and W face)

**Measurements.** I fitted a pinhole camera to Street View Apr 2023 pano `DatNmHxY9a_j-ReFgvyzRQ` (heading 357,
leafless, square-on to the S face), using the two S corners. Result: f 1026 px, heading 2.7 deg off the grid, eye
6.40. The fit reproduces the lidar pediment ends, cornice top and pediment apex to within 0.1-0.25 m. Measured from it:
- **Bays.** Seven bays, symmetric about the portico axis u -40.45, at +-5.00 / 7.40 / 9.80. The building itself is
  not symmetric: 2.1 m of wall W of the last bay and 3.8 m E of it. The attic has six windows; the pediment hides
  the middle bay.
- **Floor 1.** Windows 6.87-9.57, 1.30 wide. The centre bay is the black glazed double door with a transom (6.15-9.57,
  1.70 wide) in a 0.22 m stone surround with a cornice head.
- **Floor 2.** Windows 11.24-13.95, 1.15 wide. Every window has a stone sill; floors 1-2 also have flat stone lintels.
  Windows are dark double-hung with a meeting rail.
- **Attic.** Windows 15.59-17.39, 1.15 wide.
- **Basement (front).** Openings 4.53-5.73 hold dark louvres / grilles. Other faces get glass at max(4.53, grade + 0.2).
- **Oriels.** Two three-light oriels on floor 2, on bays 2 and 6 (u -47.85 / -33.05): 2.5 m wide, 0.60 deep,
  10.85-14.08, light frames, a grey metal hood, and a corbel with two brackets. The massing notes had only the E one,
  but the W one shows behind a tree (hood and lights).
- **Portico.**
  - Four Tuscan columns at u -44.20 / -41.75 / -39.15 / -36.70 (measured -44.23 / -41.82 / -39.23 / -36.85), centred
    on v 281.70. Each has a 0.95 m plinth, a torus, a shaft tapering from 0.72 to 0.62 m, an echinus, and an abacus
    up to the entablature underside at 13.40.
  - Porch deck at 6.15, u -44.70..-36.20 (out to the outer plinths), front at v 280.95.
  - Stone balustrade panels (0.95 m, square relief) between the outer and inner plinths and along both porch sides.
  - Nine risers of 0.179 down to the walk at 4.54, u -42.45..-38.45 (measured -42.5..-38.5), between 1.2 m stone
    cheek blocks. Three dark handrails.
  - Entablature on the massing's pediment volume: architrave to 13.74, a dark frieze 13.74-14.42 with 14 light
    triglyphs on the front and 5 on each side, a 0.42 m horizontal cornice to 15.04 with returns to the wall, and
    raking cornices along both slopes standing proud of the tympanum.
- **Main cornice.** The massing band (14.80-15.40) gets a bed moulding and a dentil course (0.14 m every 0.30 m,
  14.50-14.70) on every wall it runs along, plus a thin architrave band at 14.18-14.35.
- **Parapets.** The attic parapet has a light stone band at 18.20-18.38 and a coping at 18.78-18.86. The low W-rear
  parapet has a coping at 15.65.

**Other faces.** These can't be seen from any street, so the window positions here are assumed.
- **E face.** Six bays at v 287.60 + 3.06 k. Basement, floor 2 and attic in every bay; floor 1 in every bay except
  bay 4, which has a 2.6 m three-light bay window projecting 0.70 m (6.30-10.00, corbelled, metal hood). The massing
  notes put it "toward the middle" (Maps 3D).
- **E wing face.** One window column (basement + floor 1) at v 308.6, and a stone cornice band at 10.40-10.70.
- **W face.** The same rhythm as the E face, plus v 305.96 and 309.02. The attic only covers the front range
  (v < 292.95).
- **N wing.** Three basement + floor-1 columns, and an assumed rear service door at u -29.4 at grade.
- **N rear.** Floor-2 windows at u -50.3 / -47.1 / -43.9. Floor 1 and basement only at -50.3, because the shed
  covers the rest.
- **Upper faces over the wing roof.** Four floor-2 + attic columns (sills raised to 11.60 to clear the wing roof),
  plus one floor-2 window on the W-rear block's E face.
- **Attic faces over the terrace.** Three attic windows on the W face and two on the step face.

**Roofs.**
- A terrace access / exhaust housing on the low roof against the attic step face: u -47.0..-44.5, v 293.1..297.0,
  to 16.80, metal panel, with a door to the terrace. The lidar shows 16.4-17.0 returns there.
- A dark railing at u -50.30, v 294.0-310.2 (top 15.52, lidar line 15.5-15.7), and light paving E of it.
- Louvre slats on the S sides of the RTUs and two fans on the big unit.
- A slim brick chimney behind the pediment: u -41.38..-40.93, v 290.25..290.70, top 19.60. Street View Apr 2023
  shows a ~0.45 m stack about 1 m over the parapet on that sight line. The 2024 lidar has no returns over 18.9 there,
  so it is kept slim and short.
- The rear shed gets a coping, a 3 m dark door on its N face and a door on its W face (bike storage, assumed).

**Sign.** `SIGN_1` is a dark plaque on the base near the SE corner (u -27.6, 5.00-5.45). Its wording isn't legible
in Street View, so its text is a `(...)` note.

**Uncertainties.**
- E, W and N window counts and positions are assumed, and so are the E bay window's bay and size and the N service
  door.
- Floor-2 window heads (13.95) and the frieze / architrave bands under the main cornice are read from one pano.
- The portico entablature volume comes from the massing (the full lidar pediment width -45.70..-35.19). The real
  architrave is probably narrower over the columns, with only the cornice overhanging 1 m.
- The column and frieze colours are approximate: the columns are the shared limestone, and the frieze is dark bronze
  rather than its blue-grey.
- The chimney (see above).

**Renders.** `renders/f_svfront.png` (the Street View spot), `f_entrance.png`, `f_se.png`, `f_ne.png`, `f_nw.png`,
`f_portico_sw.png`, `f_portico_se.png`. The front matches the Apr 2023 pano bay for bay: oriels, portico, cornice,
attic and louvres.

## Export pass (fixes after review, see REVIEW.md)

- **E face**: 7 window columns (Google 3D from the E). Floor-1 flat windows are on 4 of them, and the floor-1 bay
  window is canted, three-sided, at v 292.9. There is a wide dark basement opening at the S end. This supersedes
  the "6 bays" and "bay 4" entries above.
- **Fire escape (lidar-derived)**: a steel stair on the W-rear wall. It has a landing at 11.20 (40 raw returns,
  sigma 0.03) reached by a floor-2 door at v 305.96, and a 42-degree flight to a 7.75 landing. A tree crown hides
  the last flight to grade, so that part is assumed.
- **Chimney removed**: the raw returns over it are at roof level, and the pano sight line clears the parapet only at
  ~20.3 m there. The stack in the photo stands further N, off this building.
- **NE wing roof**: dark ribbed metal (`MAT_MetalRoof`) with a limestone coping on its E and N edges.
- **Rooftop units**: refitted from a raw-point max-z map. A narrow pipe run was added at u ~-29.7, and the
  sloped housing is a skylight (`MAT_GlassDark`).
