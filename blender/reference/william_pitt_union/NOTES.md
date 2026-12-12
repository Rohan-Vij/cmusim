# William Pitt Union: massing notes (pass 1)

OSM way/154245869 (outline) with building:part way/1039983177 (the tall C-shaped slab), slug `william_pitt_union`,
collection `WILLIAM_PITT_UNION`. 3959 Fifth Ave, University of Pittsburgh student union. Not CMU (`cmu:false`).
Built 1898 as the Hotel Schenley (OSM `old_name:1898-1956`), Beaux-Arts, architects Rutan & Russell (OSM
`architect`); Pitt bought it in 1956 and it became the William Pitt Union. OSM says `building:levels=2` on the outline
(the low wings) and 11 levels (min_level 2) on the slab part. Lidar says the slab roof is 37.7 m above the Fifth Ave
grade and 41 m above the Forbes-side grade: read it as 10 storeys over a raised basement. Confirm the storey count from
Street View in the facade pass (the OSM 11 may count the basement).

## Frame and scripts

- Frame L: origin O = (-790, -180) world, rotated +43.55 deg CCW. `x = Ox + u cos - v sin`, `y = Oy + u sin + v cos`.
  u runs toward the NE (Bigelow Blvd / Schenley Plaza / Bigelow Lawns), v toward the NW (Fifth Ave / Gallagher Plaza).
  At 43.55 deg the slab's walls are straight to < 0.15 m over 53 m. The OSM outline sits at ~43.0 deg, which skews it
  0.4 m over the slab's length.
- `src/massing.py` can be re-run. It rebuilds `WILLIAM_PITT_UNION_MASSING`, runs the lidar check and saves the file.
  Every number in it has its measurement in a comment.
- Probes. Run them from `pipeline/` with `uv run python ../blender/reference/william_pitt_union/src/<x>.py`. They use
  `src/_pts.npy`, the ref.json points saved as numpy:
  - `grid.py cell u0 u1 v0 v1 [pct] [dec]` prints a percentile-z grid in L.
  - `fit_edges.py` reads `name axis a0 a1 b0 b1 z0 z1` lines from stdin and prints edge percentiles.
  - `dem.py u0 u1 v0 v1 step [dsm]` samples the DEM or DSM in L.
  - `frame.py` holds the frame (`to_uv`, `to_xy`).
- `src/lidar_only.py` runs in Blender (headless) and rebuilds the massing in memory without saving. It sorts verify's
  lidar-only cells by neighbour and lists every roof residual over 0.6 m. Output goes to
  `renders/review/lidar_only.json`.

## Site

- The tall slab runs NW-SE, parallel to Bigelow Blvd, which is about 40 m to the NE across the Bigelow Lawns.
  Fifth Ave is about 52 m to the NW, past Gallagher Plaza, a curved stepped plaza. Forbes Ave and Hillman Library lie
  to the SE. To the SW the Schenley Quadrangle dorms abut the building: McCormick Hall (NW part), Bruce Hall (SW
  corner) and the low link way/535897008 north of the north strip.
- Grade (DEM): 3.1-3.9 along the SE (Forbes) side and at the S corner of the slab, 5.5-6.1 along the NE (Bigelow) side,
  6.5-7.2 on the NW (Gallagher Plaza / Fifth) side and 8.5-9.1 on the SW (quad) side. The ground floor sits at the
  Fifth Ave grade (~6.6), so the SE side exposes a raised basement storey.
- Google 3D, 7 of 8 headings plus top-down; the 315 deg oblique would not load. Tall slab: dark red-brown brick on a
  light stone base. A light stone cornice and parapet run along the top. Arched windows fill one of the upper storeys
  in the central bays (seen on the NE face). Flat dark roof with pale penthouses. NE wing: one tall storey with a
  brown flat roof and a porch on the Bigelow side. One-storey stone entrance projections on the NW (Gallagher Plaza)
  and SE faces. A glazed hipped skylight sits in the light court, and a large hipped skylight on the SW low roof (the
  Assembly Room).

## Measured lines (frame L)

| element | value | evidence |
|---|---|---|
| slab wall faces SW / NE / SE / NW | u -2.08 / u 24.42 / v -20.72 / v 32.15 | wall returns z 20-46, p1/p99 per 4-5 m slice |
| slab NE recess (where the NE wing joins) | u 23.55, v -6.6..17.2 | 1 m slices z 20-46 |
| light court cut into the slab's SW side (C plan) | u -2.08..9.15, v -6.60..17.55 | notch walls z 20-46 |
| slab roof | 44.30 (p50 44.2-44.4, flat) | |
| parapet / cornice crown | 45.2, in a 0.6-1.2 m band on every edge, the court edges included | p90 45.15-45.2 in edge bands |
| penthouse W (stair/tank) | u 3.0..8.6, v 18.2..26.1, 47.5 | 0.5 m p90 grid |
| elevator machine room | u 9.0..15.4, v 16.4..24.1, 49.9 | |
| elevator overrun | u 7.4..11.6, v 20.2..24.2, 52.55 | DSM max in footprint 53.0 |
| penthouse S | L-shape u 10.6..15.6, v -12.4..-6.7, 47.4; bump u 12.4..14.2, v -11.2..-9.3 at 48.3 | |
| low SW block roof | 12.95, u -42.0..-2.08, v -20.72..2.6/2.85, diagonal S corner (-39.85,-15.49)-(-29.73,-20.72) | p50 12.9-13.0 |
| low SW block SW face | u -42.0 (13.8 parapet u -42.0..-41.2); OSM puts it at -39.85 | p50 grid |
| SE parapet of the low block | 13.85 along v -20.72..-20.1 | p95 row |
| Assembly Room block | u -29.2..-5.0, v 2.85..21.3 (north of v 12.8 narrowed to u -26.0), roof 15.1 | fits ball_SW / ball_N |
| Assembly Room skylight | hipped pyramid, apex (u -16.0, v 10.5) 18.7, 0.5 m/m, base u -23.2..-8.8, v 3.3..17.7 at 15.1 | p50 rows/columns |
| Assembly Room S bay | u -23.5..-14.0, v -2.0..2.85, 14.85 | p95 grid |
| Assembly Room E wall above the court roof | u -5.3..-4.4, v 2.0..17.5, 16.95 | p50 16.9-17.0 strip |
| lean-to between the Assembly Room and the slab | u -8.8..-4.4, v -6.6..2.85, 13.2 rising to 15.0 | p95 rows v -3..-6 |
| north strip (Fifth Ave side of the low block) | u -26.0..-2.08, v 21.3..32.15; OSM NW edge v 28.1 west of u -18.6; roof 13.3 | p50 13.2-13.4 |
| court roof | glazed hip, ridge 16.95 at u 0.4-0.6 from v -0.8 to 13.0; eaves 15.6 at u -4.4 (W) and 14.0 at u 7.4 (E), N hip to v 16.8; flat 13.7 deck east of it to u 9.15; S end slopes 16.6 to 14.9 at v -6.6 | p50 / DSM rows |
| light well (open to the ground) | court's E corner: u 3.4..9.15, v -6.6..-0.6, diagonal (3.4,-4.6)-(8.2,-0.6) | DSM = DEM 5.2-5.8 |
| rooftop items on the low roof | unit u -32..-28, v -8.5..-2.5 at 15.65; unit u -22.2..-19.8, v -9.2..-5.5 at 15.3; skylight clusters u -23..-15, v -16.5..-9.5 at 14.55 and u -36.6..-35.4, v -14..-1 at 14.6 | p95 grid |
| NE wing | u 23.55..39.2, v -7.45..18.85, roof 13.6 (13.3 at the NE edge) | fits NEwing_* |
| NE wing porch roof | u 39.2..43.7, v -6.2..17.6, falling from 10.25 at the wall to 9.3 (0.23 m/m) | p50 0.5 m grid |
| NE terraces / loggias either side of the wing | u 24.22..29.45: S v -20.72..-7.45, N v 18.85..31.3; flat 10.3 | fits terr_* |
| NW entrance projection (Gallagher Plaza) | u 3.1..19.3, v 32.15..37.1, 13.35 | fits NWporch* |
| SE entrance projection (Forbes side) | u 3.0..22.9, v -25.68..-20.72, 13.35 | fits SEporch* |
| SE raised terrace | u -13.5..3.0, v -25.3..-20.72, flat 6.7 (3.4 m above the 3.2 grade) | class-1 p5-p75 6.58-6.76 |
| service court roof against Bruce Hall | (-43.4,-11.0) (-43.4,-0.6) (-51.6,-0.6) (-51.6,-9.8), flat 12.2 | p5-p95 11.7-12.3 |

World corners of the slab wall line:

| corner | world x, y |
|---|---|
| S (SW x SE) | -777.2, -196.5 |
| E (NE x SE) | -758.0, -178.2 |
| N (NE x NW) | -794.5, -139.9 |
| W (SW x NW) | -813.7, -158.1 |

Other anchors (world): NW entrance projection face centre (-807.4, -145.4); SE entrance projection face centre
(-762.9, -189.7); NE wing porch face centre (-762.3, -145.8); Assembly Room skylight apex (-808.8, -183.4); court
skylight ridge midpoint (-793.8, -175.3); light well (-782.9, -178.1); SE terrace (-778.0, -200.3).

## Massing objects (`WILLIAM_PITT_UNION_MASSING`, 31 objects, 548 tris; SHADOW and COLLIDER proxies 548 tris each)

`M_Slab` (C-plan prism from the ground to 44.3), `M_SlabParapet` (0.6 m ring to 45.2), the penthouses `M_PH_West`,
`M_PH_Machine`, `M_PH_Overrun`, `M_PH_South` and `M_PH_SouthTop`. Low block: `M_LowSW`, `M_ParapetSE`,
`M_ParapetSW`, `M_RoofRaisedS`, `M_RoofUnitW`, `M_RoofUnitC`, `M_SkylightsSW` and `M_SkylightsW`. Assembly Room:
`M_AssemblyRoom`, `M_AssemblySkylight` (frustum) and `M_AssemblyWallE`. North strip: `M_NorthStrip`. Court:
`M_CourtRoof` (box with the well cut out), `M_CourtSkylight` (hip with per-corner eaves), `M_CourtSouth` (slope) and
`M_LeanTo` (slope). NE side: `M_NEWing`, `M_PorchNE` (sloped), `M_TerraceS` and `M_TerraceN`. Entrances:
`M_PorchNW`, `M_PorchSE` and `M_TerraceSE`. Also `M_ServiceCourtSW`. Each object carries `z_base` / `z_top`
properties. Every volume is closed. Ground-based volumes start 1 m below the lowest DEM cell within 1.5 m.

Materials (shared names): `MAT_BrickRed` (hotel brick), `MAT_Limestone` (base, porches, parapets),
`MAT_RoofMembraneDark`, `MAT_RoofMembrane`, `MAT_PaintedMasonry` (penthouses), `MAT_MetalPanel` (units, curbs) and
`MAT_SkylightGlass` (the two hipped skylights and the SW skylight cluster tops).

## Lidar check (hero/verify.json)

| metric | value | target |
|---|---|---|
| iou_lidar_tolerant | 0.9304 | 0.97 (gate 0.95, waived) |
| roof_residual_median_abs | 0.07 m | <= 0.15 |
| roof_residual_p95_abs | 0.36 m | <= 1.0 |
| cells_model_only_beyond_1m | 0 | 0 |
| cells_lidar_only_beyond_1m | 308 | |

The IoU waiver is recorded in verify.json. Most of the 308 lidar-only cells belong to other buildings or to trees:
- Other buildings inside the 6 m band: Bruce Hall 84, the low link way/535897008 45, McCormick Hall 25, plus 19 cells
  of wall smear in the McCormick gap.
- Trees: about 50 on the Bigelow lawn east of the wing (z 9.6-14.7, a canopy spread), about 36 along Forbes (z 11-24)
  and about 24 among the trees and steps at the E corner.
- About 15 low parapets and steps on the NW side.

Leaving out the neighbour cells gives a tolerant IoU of about 0.96.

Residuals over 0.6 m that remain (`lidar_only.py`), none of them structural:
- Cornice crown cells at the slab edges: DSM 44.9-45.2, model 44.3 inside the 0.6 m parapet ring.
- A 1-2 m strip at the Assembly Room's NE corner (u -9..-7, v 8-10, 16.2-16.6).
- The strip between the Assembly Room and McCormick Hall (u -27..-25, v 5-11, 15.5-17).
- Two cells of the north strip next to the Assembly Room.

## Notes for the facade pass

- Slab: dark red-brown brick over a light stone base. The ground floor is at the Fifth Ave grade (~6.6). On the SE
  (Forbes) side the grade drops to 3.2, so a raised basement storey shows there. Storeys: about 37.7 m from the
  ground floor to the roof. Expect a tall lobby storey (about 5 m), then 3.4-3.6 m hotel floors. One upper storey in
  the central bays has round-arched windows (NE face, Google 225 deg; check the other faces). Light stone cornice and
  parapet to 45.2. The window module is regular; take the bay rhythm from Street View on Bigelow Blvd and from
  Gallagher Plaza.
- NE (Bigelow) side: the NE wing is one tall storey with a flat roof (13.6) and a shallow-pitched porch on its NE face
  (10.25 falling to 9.3, from u 39.2 to 43.7). The two flanking flat terraces at 10.3, about 4.5 m above the 5.7 grade,
  read as one-storey loggias or porches against the slab. Model them as covered porches or loggias with a
  balustrade; confirm in Street View whether they are open.
- NW: the one-storey stone entrance projection (13.35) faces Gallagher Plaza and Fifth Ave. Possibly a porte-cochere
  or portico; it may be the main entrance.
- SE: the one-storey entrance projection (13.35) faces Forbes / Hillman. West of it is a flat 6.7 raised terrace whose
  edge or walls are unknown; it may be a plaza deck with steps to Forbes. The facade pass should check steps and
  balustrade and add a ramp or steps so the walk test can reach the entrance.
- Court: the glazed hip skylight (`MAT_SkylightGlass`, or an `*Atrium*` glass name for night lighting) covers the
  hotel's old light court. Its E corner is an open light well down to the ground, about 5 x 6 m. Keep it open.
- Assembly Room: a large hipped skylight (glass) on a 15.1 flat roof. The other low roofs are dark membrane with skylight
  strips and units.

## Uncertainties

- The storey count and floor heights are not measured. The lidar gives only the roof levels.
- The NE terraces (10.3) could be open terraces with parapets rather than roofed loggias. Their height above grade
  (4.5 m) suggests the roof of a one-storey porch.
- The SE raised terrace (6.7) and the service court roof against Bruce Hall (12.2) are lidar-only structures that are
  in neither OSM outline. They are modelled so the sim has no hole there. The service court roof may belong to Bruce
  Hall.
- The SW face is 2.1 m outside the OSM edge, and the Assembly Room's west wall is 1.9 m outside it (u -29.2 against
  OSM -27.3). Both follow the lidar.
- The 315 deg Google oblique failed to load: tiles stalled twice.

## Sources

- OSM way/154245869 and way/1039983177 tags (architect Rutan & Russell, start_date 1898, old_name Hotel Schenley,
  wikidata Q8016943, en.wikipedia "William Pitt Union").
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1), from ref.json.
- Google Maps 3D obliques, used as reference only and not saved.

## Facades (pass 2)

Script `src/facades.py` can be re-run. It re-runs `massing.py` in memory, rebuilds every child collection except
`_MASSING`, adds box UVs, runs the lidar check and saves. The method is the Webster Hall one: each exposed band of
each massing face gets a skin 0.12 m proud with recessed openings (glass 0.10 m back). The massing stays the shadow
and collider source. Cover sampling is 0.25 m out from the face, because the low block's north edge runs 0-0.25 m off
the Assembly Room's south wall.

**Massing changes in this pass** (`massing.py`; backup in `src/massing_prefacades.py.bak`). Both keep the roof tops,
so the lidar fit does not change:
- `M_PorchNW` is now the portico entablature only (11.45-13.35) over a new deck, `M_PorchNWDeck` (top 7.15).
  The portico is open.
- `M_PorchNE` is now a 0.35 m canopy with the same sloped top, over a new deck, `M_PorchNEDeck` (top 6.50). The porch
  is open. The new material `MAT_DarkBronze` covers the canopy edges.

### Evidence
- Street View, Sep 2022, Bigelow lawn (40.44389, -79.95418), heading 226 (NE elevation).
- Street View, Oct 2024, Fifth Ave / Gallagher Plaza (40.44404, -79.95539), heading 136 (NW elevation and portico).
- Forbes Ave, 3960-3970 (40.44304, -79.95415 and 40.44311, -79.95391): the SE face is hidden by trees and parked
  trucks.
- Storeys: 10 storeys and 121 ft (Pittsburgh Magazine, "MultiStories: The Hotel Schenley"). Wikipedia "William Pitt
  Union" says the Bigelow porch was enclosed as the Lower Lounge about 1911. It also says a Forbes Ave entrance and
  plaza were made at basement level in 1980-83, and that a west entrance faces the Schenley Quadrangle and Litchfield
  Towers.

### Storeys and order (slab)
- Main floor at 7.15. Floors 2-10 start at 13.20 and repeat every 3.456 m up to the 44.30 roof. Window rows run
  floor + 0.75 to floor + 2.60.
- Dark red brick (`MAT_BrickRed`) with cream limestone (`MAT_Limestone`) trim:
  - a water table up to 7.45;
  - a belt at 12.85-13.25, level with the portico top;
  - a string course at 33.70-33.98 over the 7th-floor arches;
  - a sill course at 40.60-40.85 under the 10th floor;
  - a bed mould and crown cornice at 43.45-44.30 (0.55 m projection) with cornice blocks every 0.9 m;
  - the parapet to 45.2, with its coping.
- Paired windows: two white-sashed double-hungs and a 0.30 m stone mullion in one cream stone frame (jambs, lintel,
  sill).
- Bay patterns (frame L):
  - **NE:** pair stacks at v -17.82, -9.82, -3.52, 0.88, 5.28, 9.68, 14.08, 21.28, 29.28. Single-light stacks at
    v -13.82 and 25.28. Narrow slots at v -1.32, 3.08, 7.48, 11.88. On the 7th floor the three middle pairs are
    round-arched with stone archivolts and keystones, with oculi on the slot lines, over a bracketed stone balcony
    with a balustrade at the 6th-floor sills.
  - **NW and SE:** pair stacks at u 1.17, 6.17, 11.17, 16.17, 21.17, with slots at u 8.67 and 13.67.
  - **SW** (above the low roofs): the NE outer pattern.
  - **Light court:** plain single windows every 2.7 m, plus ground-level lights in the light well.
- Main-floor windows: tall (8.10-11.90) under flat brick arches with keystones, where the main floor is exposed.

### Entrances
| entrance | faces | frame L | world x, y | sill | what is modelled |
|---|---|---|---|---|---|
| Main (portico) | Gallagher Plaza / Fifth Ave (NW) | doors u 6.13 / 11.20 / 16.27 on v 32.15 | centre (-804.0, -149.0) | 7.15 | open portico: 4 stone columns (plinth, base, tapered shaft, echinus, abacus) at u 3.60 / 8.67 / 13.73 / 18.80, v 36.45; deck 7.15; 3 risers of 0.15 m across the full width (v 36.90-37.95) from the plaza at 6.55; cheek blocks; 2 handrails by the inner columns (u 8.20 / 14.20, off every door axis since the export pass); 3 dark double doors (3.75 m with transoms) in stone surrounds; stone responds |
| Bigelow (Lower Lounge porch) | Bigelow lawn plaza (NE) | centre bay v 5.7 on u 39.2 | (-765.5, -148.9); step foot (-760.8, -144.4) | 6.50 | open porch: deck 6.50 under the dark canopy, 6 slim black posts on the wing's pier lines (v -5.95 / -2.19 / 3.07 / 8.33 / 13.59 / 17.40; two flank the centre door, none on the step axis), 6 risers of 0.15 m (v 2.30-9.10, u 43.70-45.68) from the plaza at 5.60, 2 handrails at the step ends (centre rail dropped in the export pass), edge rail; glazed centre bay with doors, storefront bays, grille transoms, brick piers, stone entablature |
| Forbes (1980-83, basement level) | Forbes Ave / Hillman (SE) | u 12.95 on v -25.68 | (-762.9, -189.7) | about 3.25 (grade) | 9.2 m glazed entrance (3.6 m high, 6 bays, transom bar) under a stone canopy slab; at grade, no steps |
| West (Schenley Quad) | quad (SW) | v 1.2 on u -42.0 (moved from v -0.5 in the export pass, clear of the slot behind M_ServiceCourtSW) | (-821.3, -208.1) | about 8.95 (grade) | ASSUMED: glazed double door with a stone head. Wikipedia names a west entrance, but its position was not seen |
| Service door | quad (NW face of M_ServiceCourtSW) | u -46.0 on v -0.6 | (-822.9, -212.1) | grade | ASSUMED (export pass): steel door 1.2 x 2.4 m with a stone head, steel louvres high on the NW and SW faces |
| Loading dock | not found | | | | none modelled; probably in the service court by Bruce Hall |

All entrance steps and decks are in the collider (risers 0.15 m or less). Rails, handrails and balusters are
`*_DETAIL` / `cm_collide = 0`.

### Other faces
- **NE wing:** 5 bays at 5.26 m spacing.
  - Under the canopy: storefront bays at 6.52-9.70, with a glazed centre bay.
  - Above the canopy: dark bronze grille windows at 10.35-12.30.
  - Brick piers, stone architrave at 12.60 and entablature cornice to 13.60.
  - The side faces have tall shopfront windows.
- **NE terraces** (10.3) either side of the wing: one storey, glazed bays (6.7-9.3) in brick, stone entablature,
  stone balustrade on top.
- **SE projection** (13.35): limestone, with the Forbes entrance and basement lights below and main-floor windows
  above.
- **SE raised terrace** (6.7): stone retaining faces, with a stone balustrade on its SE and SW edges.
- **Low blocks** (SW block, Assembly Room, north strip): brick, stone water table, tall main-floor windows, basement
  lights where the grade drops, stone coping.
- **Penthouses:** painted masonry with a stone coping.
- **Roofs:** slab roof hatches and vents, low-roof vents, and glazing ribs on the court hip skylight and the Assembly
  Room pyramid skylight.

### Signs
None modelled. No legible wording was seen on the building in the panoramas: the portico frieze is plain, and its
banners are temporary.

### Landscape hand-off
- Gallagher Plaza in front of the portico steps (from v 37.95 outward; world around (-808.0, -144.8)): paving, the
  low planters and the Fifth Ave fence.
- Bigelow plaza and lawn in front of the NE porch steps (from u 45.7; world around (-760.8, -144.4)): the patterned
  brick and paver plaza, the flower beds either side of the steps, lamp posts, the paths across the lawn, and the
  ramps with glass rails beside the terraces.
- The Forbes entrance plaza (SE, world around (-762.9, -192)).
- Access to the SE raised terrace at 6.7 (steps or ramp not seen); corners (-782.4, -207.6) and (-770.4, -196.3).

### Uncertainties
- The SE face and the Forbes entrance were not seen clearly (trees and trucks). The entrance glazing and canopy are
  assumed.
- The west (quad) door position is assumed.
- Export pass: the quad-side (SW) windows of the low SW block, the Assembly Room and the north strip are assumed (not
  seen): main-floor windows on the 3.6 m rhythm with the sill 0.9 m over the quad grade (8.9-9.1) and the head under the
  coping band. The service-court block's steel door and louvres are assumed too; the block stays (it is in no OSM
  outline, and no procedural building covers it, so dropping it would leave a hole against Bruce Hall).
- Export pass: the 2nd-floor windows on the NW and SE faces are plain (no stone surround) and the main string course
  sits at 16.36-16.66 under the 3rd-floor sills (Street View, Fifth Ave, Oct 2024); the SE face is assumed to match.
- Export pass: the penthouse paint is merged into MAT_Limestone and the shopfront glass into MAT_GlassDark (9 materials).
- The NE terraces (10.3) are modelled as glazed one-storey blocks with balustrades. Street View shows only brick, a
  window pair above them and ramps or rails at their feet.
- The floor heights are fitted, not measured: 9 equal storeys from 13.20 to 44.30. This matches the 9 rows seen above
  the portico and the 8 rows above the 13.6 wing.
- The NE porch deck level (6.50) and the portico deck (7.15) come from the riser counts in Street View and the DEM.

### Metrics after the facade pass
- `hero.mjs verify`: ok=true.
  - iou_lidar_tolerant 0.9374 (waived as before; it was 0.9304 after the massing pass).
  - roof_residual_median_abs 0.07 m, p95 0.37 m.
  - cells_model_only_beyond_1m 0; cells_lidar_only_beyond_1m 278.
  - iou_lidar 0.8808.
- `hero.mjs stats`: ok=true.
  - 31,772 triangles, 134 objects, 11 materials.
  - SHADOW 572/3000, COLLIDER 15,254/16,000.
- Renders (EEVEE, eye 1.6 m above `REF_terrain` at the pano positions): `renders/facades/sv_bigelow.png`,
  `sv_fifth.png`, `sv_forbes.png`, `close_portico.png`, `close_porchNE.png` and `aerial_sw.png`.
