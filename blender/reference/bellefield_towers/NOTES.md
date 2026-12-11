# Bellefield Towers: massing notes (pass 1)

OSM `way/104205387`, slug `bellefield_towers`, collection `BELLEFIELD_TOWERS`. 100 N Bellefield Ave, at the NE
corner of Fifth Ave and N Bellefield Ave (Oakland). Operator is the University of Pittsburgh. **Not CMU: `cmu:false`.**
It is a mid-1980s office tower built by National Development Corp. on the site of the 1889 Bellefield Presbyterian
Church (Frederick J. Osterling). The church was demolished in 1985 except for its bell tower. Its neighbours are
Webster Hall (hero `webster_hall`), about 5 m east across a covered alley, and the Webster Hall Parking Garage, which
abuts the north wing.

Script: `src/massing.py`. It is re-runnable and saves the file. The analysis helpers are `src/rot_grid.py`,
`src/fine_grid.py`, `src/edges.py`, `src/fit_curve.py`, `src/classify.py` and `src/lidar_grid.py`, which writes
`src/_pts.npy`.

## Frame

The plan frame is **TH = 18.8°** CCW from east. `u` runs along the north wall (ESE) and `v` runs along the
N Bellefield Ave west wall (NNW). `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. The W wall line fits at
18.77° and the N wall at 18.84°, and they are square to each other. The Fifth Ave south wall is not on this grid. It
runs almost due E–W in world space (`v = 363.05 − 0.243 (u + 423.50)`).

## Massing objects (all closed and opaque; 11 objects, 312 tris)

| Object | Plan (u, v) / world | Top | Notes |
|---|---|---|---|
| `M_Body` | Slab: W wall u −444.85, E wall u −423.50, N wall v 420.65, S wall as above. Corners: SE (−517.90, 207.20), NE (−536.47, 261.73), NW (−556.68, 254.85). An **R 14.75 arc** (centre world (−529.57, 220.98)) runs from the W-wall tangent at (−543.53, 216.22) round to the S wall. This is the rounded Fifth/Bellefield corner. | roof **41.02** | Roof returns are 40.94–41.09. The ground is 9.9 (Fifth Ave) to 12.4 (NW). |
| `M_Parapet` | 0.70 m ring inside the whole slab edge | **42.56** | Crown returns are 42.35–42.60, spread over 0.75 m. |
| `M_Core` | u −430.85..−418.45 × v 378.75..405.65. World SE (−518.18, 223.69), NE (−526.85, 249.16), NW (−538.59, 245.16). Rounded SW corner, R 4. | roof **45.55** | Taller east block: stair/elevator core plus a mechanical floor. It projects 5.05 m east of the slab's E wall over its whole length, with roof returns out to u −418.5. **Assumed full height from the ground**: the lidar sees only its roof. |
| `M_Overrun` | u −425.6..−423.4 × v 393.9..399.4, world centre (−529.68, 238.69) | **50.0** | Elevator overrun. Returns are 48.6–50.5 with a median of 49.85. |
| `M_Deck` | u −429.0..−424.1 × v 406.3..415.8 | **43.09** | Raised deck or screened plant in the NE of the main roof. White units show on it in Google 3D. |
| `M_Unit` | u −433.6..−430.4 × v 406.2..409.4 | **43.89** | Rooftop unit. |
| `M_LowNorth` | u −444.85..−418.55 × v 420.65..428.55. World NW (−559.22, 262.33), NE (−534.33, 270.80). | **18.02** | Two-storey north wing. Its roof carries white units. The garage abuts it at v ≈ 429. |
| `M_LowEast_S` / `_N` | u −423.50..−418.55, v 405.65..411.6 / 411.6..420.65 | **19.44** / **17.90** | One- to two-storey strip on the slab's E wall, north of the core. |
| `M_LowSE_S` / `_N` | u −423.50..−418.75, v 365.6..371.1 / 371.1..378.75 | **15.42** / **18.22** | Low block on the slab's E wall at the Fifth Ave end, 2.5 m behind the S wall. Its returns (15.4) run on east to u −414.5 as Webster Hall's hero `M_WestAnnex`. That annex is the brown-brick entrance vestibule of "4401 Fifth Ave" per Webster's review, which is probably this building's Fifth Ave entrance. This model stops at Webster's `PASS_W` line (u −418.75) to avoid a double. |

Materials: `MAT_PrecastTan` (0.76, 0.68, 0.56) for walls and `MAT_RoofMembraneDark` (0.17, 0.17, 0.18) for every
flat roof (dark in imagery). UVs are box-projected at 1 m. The material is assigned by face normal.

## Elevations (Google 3D obliques, Dec 2026 survey; no imagery saved)

- **Fifth Ave (S), the SW curve and N Bellefield Ave (W):** one continuous skin. Horizontal **ribbon windows**
  (dark tinted glass bands about 1.4–1.6 m tall) alternate with tan/buff precast **spandrel bands**, and the bands
  wrap the R 14.75 curve without a break. There is a light coping band on the parapet. The **ground floor along
  N Bellefield Ave is an open arcade**: the upper floors are carried on free-standing columns over a recessed
  glazed base for roughly the southern two-thirds of the W wall. The facade pass must cut it, because the collider
  comes from the render meshes. The arcade's depth is unknown (about 2–3 m from the oblique). Check it on Street View.
- **North face** (above the low wing, facing the garage) and the **east face** (on the alley): plain tan
  precast/brick wall with **punched windows** in a regular grid, not ribbons. A narrow reddish vertical strip runs
  up the east side near the core. It may be a stair window column; check it.
- **Core block:** lighter, slightly pinkish-beige panels with a rounded SW corner (mirroring the main corner). A
  **circular medallion / round window** sits high on its south face, visible from Fifth Ave.
- **Low north wing:** two storeys of plain wall, with rooftop units.
- **Floors:** the main roof is 41.02 over a grade of 9.9–10.4, so about 31 m. The OSM `building:levels=8`
  probably undercounts. The obliques suggest a tall ground floor or arcade (about 4.5–5 m) plus about 8 ribbon
  floors at about 3.25 m, so 9 storeys. The facade pass should count the bands on Street View before fixing the
  module.
- **Entrances (to confirm):** probably on Fifth Ave at the SE low block or vestibule, and under the Bellefield
  arcade. Low returns (2.5–3.7 m above grade) form a flat **canopy** about 6 × 3 m off the NW corner at world
  (−561.3, 256.2): u −452..−445.5, v 420.8..425.9, top about 14.65. It is outside OSM and not modelled. It is
  probably a north entrance or service canopy on N Bellefield Ave, which the facade pass can add as a detail. A
  few 3–7 m returns sit in front of the SE block on the Fifth Ave plaza (world about (−516, 207)): possibly a
  canopy or sign.

## Bell tower: open question

The **Bellefield Presbyterian Church bell tower** (OSM `way/104206036`; Gothic sandstone, Osterling 1889; returns up
to 46.15, pinnacles about 43.7) stands **free in front of the SW curve**. Its lidar footprint is world x −542.6..−535.6,
y 198.4..206.3 (u −448.2..−442.0, v 362.1..368.8). Its nearest corner is about 1.5–2 m from the curved wall at roof
level, and the OSM outlines are 1.8 m apart. It is **not in and does not touch** this outline, so it is **not
modelled here**. It stays a procedural building. Open question for the user and orchestrator: it is a landmark at
the Fifth/Bellefield corner and deserves its own hero (slug e.g. `bellefield_church_tower`, `cmu:false`). Until
then, do **not** pass it to `--hide`.

## Lidar check (`hero.mjs verify`)

`roof_residual_median_abs` **0.03**, `roof_residual_p95_abs` **0.19**, `cells_model_only_beyond_1m` **0**,
`iou_lidar_tolerant` **0.7767** (513 lidar-only cells). Every lidar-only cell lies inside verify's 6 m band and
belongs to something else (`src/classify.py`):

| Source | Cells |
|---|---|
| Webster Hall Parking Garage (abuts the north wing) | 188 |
| Webster Hall (5 m east) | 156 |
| Street trees on Fifth Ave and N Bellefield Ave, and trees at the NW corner | ~105 |
| Bellefield Presbyterian Church bell tower | 27 |
| Webster hero's alley structures (`M_WestPassage` / `M_WestAnnex`, u −418.75..−414.3) | 27 |
| NW canopy and Fifth Ave plaza returns (not modelled, see above) | ~10 |

Excluding the neighbours and trees, the tolerant IoU is about 0.99. Suggested waiver for the export pass:
`--accept-iou "Webster Hall Parking Garage (188 cells), Webster Hall (156), its alley annex/passage (27), the separate Bellefield church bell tower (27) and street trees (~105) lie inside verify's 6 m band; excluding them iou_lidar_tolerant ≈ 0.99, 0 model-only cells"`.
The worst roof cells are 45.58 against 46.0–46.5 on the core roof, from small units on it.

## Uncertainties

- The core's east projection (u −423.5..−418.45) is modelled full height. It could instead be a cantilevered
  upper block over the alley; check it from Fifth Ave on Street View.
- The SE low block (15.42 / 18.22) and its relation to Webster's west annex: both may be one vestibule.
- Arcade depth and extent on N Bellefield Ave, storey count, and the NW canopy.
- The wall faces are the outermost roof returns + 0.1 m. Any cornice or coping projection of the parapet is not
  separated.

## Sources

- WESA, "Historic Bellefield tower demonstrates balance of preservation and progress"
  (https://www.wesa.fm/post/historic-bellefield-tower-demonstrates-balance-preservation-and-progress)
- Father Pitt on the Bellefield church tower (https://fatherpitt.com/?p=6398)
- USGS 3DEP PA_17County_D24 lidar (2024), via `ref.json`; OSM `way/104205387`, `way/104206036`.

## Facades (pass 2)

Script: `src/facades.py` (re-runnable; keeps `BELLEFIELD_TOWERS_MASSING`, rebuilds every other child collection, box UVs,
saves). `src/grade.py` samples the lidar ground. 33 objects, **11,376 triangles** including the massing; 8 materials.

Evidence (Street View only, nothing saved or traced):
- Nov 2024 N Bellefield Ave, pano `VZWhgMY2nfPkEAVdOQpJJg` (40.44714, −79.95218), heading 72: the whole W face.
- Nov 2024 pano `WfxowpKpgttd1VWmlLMaWg` (40.44734, −79.95228), headings 105 and 150: the NW corner and the N face.
- Nov 2024 pano `bzzuajGfai6RSms8Weqmkw` (40.44669, −79.95198), headings 15 and 40: the SW curve and the bell tower.
- Dec 2024 Fifth Ave, panos `4UBWFYfkPsBmeXL-9J2JKg` and `8p74l8HgJtyHpuAK-6fzVQ`: the Fifth Ave face, the brick core
  and the 4401 Fifth Ave entrance.

What the building is (it corrects the pass-1 guesses):
- **8 storeys, as OSM says.** There are 5 ribbon floors (floors 4–8, pitch 3.85 m, glass 1.95 m, sills 22.50 / 26.35 /
  30.20 / 34.05 / 37.90) on a slab whose soffit is at **20.60**. Under it is a 3rd floor (ribbon 18.60–20.20) and a
  2-storey base. The cladding is cream (`MAT_PrecastTan`, now 0.80/0.76/0.68; it looked tan in low sun), with
  blue-tinted reflective glass (`MAT_GlassBlue`) in ~1.5 m lights.
- **The "arcade" is two different things.** North of v 397.5 on N Bellefield Ave, the base is a 2-storey **parking
  podium**: cream tile with a mauve-rose tile base and a rose stripe (`MAT_TileRose`), up to **18.05**, the same level
  as the north wing roof. On it is a **colonnade terrace**: 5 short round columns (v 420, 415, 410, 405, 400) and a
  railing, with the 3rd floor recessed 2.5 m behind. From v 397.5 south and all round the curve, the three lower
  storeys are a **recessed curved lobby** behind **tall round columns** (v 395, 388, 381, and arc lengths 6 and 13 m).
  The lobby has a storefront to 14.60, a white sign band ("Bellefield Towers / 100 North Bellefield Ave"), 2nd-floor
  glazing, a cream spandrel with a rose stripe and the 3rd-floor ribbon. The column line is 0.55 m inside the slab face.
- **The massing is cut to match** (the massing renders and is the collider's exact core). `M_Body` is now the slab
  only (20.60–41.05). `M_BodyMid` (18.05–20.60) has the whole W wall and the curve 2.5 m back. `M_BodyBaseHi`
  (13.70–18.05) has the lobby recess. `M_BodyBaseLo` (ground–13.70) also has the **garage porch** (v 398.8–414.6,
  1.5 m deep) and the **vehicle bay** (v 405.6–414.6, 6 m deep). The top-down lidar fit is unchanged.
- **The Fifth Ave face** is only 10.4 m of straight wall. Its top ribbon runs on from the curve; the 4 rows below and
  the 3rd floor are one group of lights between a 1.0 m west and a 1.6 m east solid pier. Under them is a 2-storey
  storefront (10.90–16.55, transom 14.6) on a 1.2 m maroon plinth (the sidewalk is at 9.7), and a rose band.
- **The core is maroon-brown brick** (`MAT_BrickRed`, the same as Webster's west annex), not pinkish panels. Its 5 m
  east projection faces Fifth Ave with a stack of **6 glass-block panels** (`MAT_GlassBlock`, one per floor from the
  3rd up) and a **round stone medallion** (D 2.5, centre 43.3) at the top. It does reach the ground: its base is the
  brick vestibule (`M_LowSE_*`, now brick too).
- **N and E faces:** punched windows (1.6 × 1.95 m) with cream surrounds on the ribbon floors. There are 6 per floor on
  the N face. On the E face there are 3 per floor above the SE block and 4 above the low E strip.
- **Roofs:** a metal coping cap on the slab parapet, and stone copings on the core and the overrun. The 2024 DSM is flat
  on the N wing roof (18.0) and the raised deck (43.1), so no extra rooftop units are modelled (a first try with units
  there pushed p95 to 0.59).

### Entrances

| Entrance | Faces | Where (world x, y) | Sill / grade | Model |
|---|---|---|---|---|
| Main lobby, "Bellefield Towers / 100 North Bellefield Ave" | N Bellefield Ave, through the column arcade | doors centre (−544.3, 226.2), plan u −442.35, v 388.5–390.5 | 10.90 / arcade 10.83–10.93 | glazed double doors in a metal frame on the recessed lobby glass, under the sign band (`SIGN_1`); level with the arcade floor |
| 4401 Fifth Ave entrance | Fifth Ave sidewalk | doors centre (−516.2, 210.7); stair foot (−515.1, 207.5) | 10.90 / sidewalk 9.82 | glazed pair with a transom, in a brick portal on the vestibule (`M_LowSE_S`); 1.2 m landing and **7 risers of 0.154 m** (0.30 m treads), rose cheek walls, 3 handrails (`RAIL_DETAIL`) |
| Garage vehicle entrance | N Bellefield Ave | bay centre (−553.3, 244.9), v 405.6–414.6 | grade 10.9–11.1 | open 6 m deep dark bay under the "CLEARANCE" header (13.70; `SIGN_2` is a note because the wording is not legible) |
| Garage porch service door | N Bellefield Ave, inside the porch | (−548.7, 236.0) | grade 10.92 | steel door next to a glass-block panel, 1.5 m back behind 3 porch columns |

There is no other public door in Street View. The N face abuts the Webster Hall garage, and the E face is on the covered
alley.

### Landscape hand-off

- **Fifth / Bellefield corner plaza** around the bell tower (about (−539, 203), grade 9.97). It has hedges and planting
  beds, low stone walls and the tower's own steps. It belongs with the bell tower, which is still procedural.
- **Arcade floor** under the slab along N Bellefield Ave and the curve, v 379–397.5 (grade 10.0–10.9). It is paving
  between the columns, and there are shrub beds in front of the lobby on the W side.
- **Garage driveway apron** on N Bellefield Ave, v 405.6–414.6, about (−553, 245).
- **NW canopy:** a flat canopy about 6 × 3 m (top about 14.65) at about (−561.2, 256.1), off the N wing's W face. It is
  outside OSM and probably belongs to the Webster Hall garage. It is not modelled.

### Lidar check after the facades

`hero.mjs verify`: `roof_residual_median_abs` 0.03, `roof_residual_p95_abs` 0.19, `iou_lidar_tolerant` 0.7776 (511
lidar-only cells, all neighbours and trees as in pass 1), `iou_lidar` 0.7084, `iou_osm` 0.9497,
`cells_model_only_beyond_1m` 0, `model_max_z` 50.28 (DSM 50.5). There is no regression against the massing (0.7767,
p95 0.19). The pass-1 `--accept-iou` waiver text still applies.

### Still uncertain

- Lobby recess depth (2.5 m) and the 3rd-floor setback behind the short columns. They are read from the oblique Street
  View angle, not measured.
- The ground-floor glass is one blue tint, although the curve lobby reads slightly green in Street View.
- The E-face window counts and the core's E face (plain brick here) are not visible from any public street.
- Street View renders are in `renders/facades/` (W, SW, SE, NW; workbench, eye 1.6 m over `REF_terrain`).
