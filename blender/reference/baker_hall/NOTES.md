# Baker Hall (`baker_hall`, OSM way/27590907): massing notes (pass 1)

Scripts are in `src/`. They are plain Python (`uv run python` from `pipeline/`) unless marked Blender:

- `massing.py` (Blender, re-runnable, saves the file) rebuilds `BAKER_HALL > BAKER_HALL_MASSING`.
- `planefit.py` does robust roof-plane fits on the raw lidar.
- `lidar_probe.py` covers `box`/`multi`/`prof`/`hist`/`img`.
- `dsm_map.py` draws the DSM picture.
- `classify_cells.py` (Blender, read-only) triages the lidar-only cells of the verify check.

All of these work in the same G frame as Doherty Hall (TH = −15.04°).

## 1. Building facts

- **Baker Hall** was built in **1914 and 1919** by **Palmer & Hornbostel** (Henry Hornbostel). It was first called the Central
  Building / Administration Hall (hmdb marker on the east side of the building). Baker and Porter Hall form one continuous
  yellow-brick Beaux-Arts range along Frew St / the south side of the Mall, with **Porter Hall** (way/27549961) adjoining on
  the **west** and **Hunt Library** to the east (≈ 17 m gap at u 209…226).
- The site rises ≈ 6 m from west to east: grade is 15.9 at the Porter party wall and 22.0 at the east face. Hornbostel sloped the
  long corridor instead of putting stairs along it (hmdb / CMU sources). The four roof segments step up with the grade
  (ridges 36.5 → 38.2 → 39.9); the east pavilion is lower again (37.9).
- OSM `building:levels` = 3. Eaves sit 13–17 m above the local grade, which suggests 3 storeys over a raised basement plus the attic. The
  facade pass must confirm this from imagery.
- Interior notes for flavour (not modelled): Guastavino vaulted terracotta stair, and the long corridor running through Baker into Porter.

Sources (published, OK for the manifest `sources`):
- hmdb marker "Baker Hall" (Palmer & Hornbostel, 1914/1919, formerly Central Building / Administration Hall): https://www.hmdb.org/m.asp?m=263375
- CMU Libraries digital collections, "Baker and Porter Hall": https://digitalcollections.library.cmu.edu/node/91293
- CMU University Press, Hornbostel journals (Baker Hall vaulted terracotta staircase): https://www.cmu.edu/university-press/news-events/henry-hornbostel-journals
- SAH Archipedia, Carnegie Mellon University campus: https://sah-archipedia.org/buildings/PA-01-AL43

**No Google 3D / Street View survey was possible in this pass.** The Chrome tab never rendered: every screenshot injection
timed out while other lanes held the browser, which is the same failure Doherty hit. Materials, window modules and entrances (§5) are
therefore NOT confirmed from imagery. The facade pass must do the 8-heading oblique + Street View survey first. URLs
(centre world (40, −389)): `uv run python landscape_context.py geo gmaps 40 -389 <heading>`.

## 2. Frame and OSM offset

- G frame: u is TH = −15.04° CCW from east (the long axis, ESE along Frew St / the Mall) and v is 90° further (NNE, toward the Mall).
  `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. Converting a world point: `u = x cos TH + y sin TH`, `v = −x sin TH + y cos TH`.
  OSM edges are axis-aligned in this frame to within 0.3 m, so Baker sits on the same grid as Doherty across the Mall.
- **The OSM outline is offset ≈ 6 m east (+u) from the lidar building** (every wing edge: OSM N1 76.2–92.8 vs lidar 70.0–87.4,
  N2 115.2–131.7 vs 109.0–126.3, …); v agrees to within ~1.5 m. The massing follows the lidar. Consequences:
  - The **Porter party wall is at u 68.6** (world (−25.9, −360.7) … (−30.8, −379.1)), not at the OSM shared edge (u ≈ 76.3).
    West of it, Porter's roof is ≈ 8 m lower (≈ 26–29). Baker's B1 ends there in a full-height gable wall.
  - **Integration:** Porter Hall's procedural building (way/27549961, OSM to u 76.4) overlaps Baker's real volume for the
    first ≈ 7.8 m (u 68.6–76.4, both the bar and the N1 wing). It is lower than Baker, so it should mostly hide inside the hero.
    Check this in the app; an outline trim or override on Porter belongs to the integrate step (shared files), not this lane.
  - `iou_osm` (0.67) is meaningless for this building.

## 3. Plan (lidar roof-edge lines; walls are probably ~0.3–1.5 m inside the eaves, see §5)

| Part | u | v | Notes |
|---|---|---|---|
| Bar B1 | 68.6–106.5 | −374.1…−355.1 (N eave) | west segment |
| Bar B2 | 106.5–145.6 | −374.5…−355.3 | |
| Bar B3 | 145.6–183.6 | −375.8…−354.1 | highest segment |
| East pavilion E-W block `M_EW` | 183.6–209.2 | −373.3…−356.6 | gable on the east face (u 209.2) |
| East pavilion N-S block `M_B4` | 189.3–209.2 | −380.4…−349.9 | hipped, projects both sides |
| Mall wings N1 / N2 / N3 | 70.0–87.4 / 109.0–126.3 / 147.9–165.4 | −356.6…−339.3 | north ends hidden under the Mall tree canopy; roof returns stop at −339.3 for all three |
| Frew St wings S1 / S2 / S3 | 88.2–105.4 / 127.0–144.4 / 165.5–184.1 | −374.1 / −374.5 / −377.4 … −394.4 / −394.5 / −395.3 | S3 has a gutter at v −377 between it and B3 |

The bar's **north wall is at v ≈ −356.6** where each Mall wing joins: the wing roofs run in to it and the cross-gables rise from
it. Between the wings, roof points continue to −355.1 / −355.3 / −354.1, so those lines are most likely the **eave overhang**
(≈ 1.5 m; ≈ 2.5 m on B3). The facade pass should put the bar's north brick face near −356.6 and model the eave projection.
The south eave lines (−374.1…−375.8) may hide a similar overhang; the S1/S2 gable faces read at ≈ −373.5 / −374.5.

## 4. Massing (all lidar; z = NAVD88 − 272)

Each block is a convex solid: plan rectangle ∩ below the minimum of its roof planes ∩ above local ground − 1 m. Blocks overlap
where roofs interpenetrate. Pitched planes are lifted `ROOF_LIFT = 0.12` (max-surface DSM bias, see `massing.py`).
Slopes: bar and cross-hips 0.42–0.47 (≈ 23–25°), wing margins 0.39–0.49, wing tops 0.12–0.17, east pavilion 0.28–0.38.

| Object | Top | Notes |
|---|---|---|
| `M_B1` (+ `_NorthEave1`) | hip, ridge along u at v −364.4, 36.53 | gable wall on the west (Porter side), hip end on the east (eave 33.4 at u 106.5) |
| `M_B1_SouthShelf` / `M_B1_NorthLip` | 33.10 / 33.15 | flat gutter / cornice strips along the eaves |
| `M_B1_CrossN1` | ridge along v at u 78.3, 36.6 | full-height **gable on the north wall above N1**; short raised hip (+0.5 m) down the south slope to the shelf |
| `M_B1_CrossS1` | ridge along v at u 96.5, 36.5 | full-height **gable on the south face above S1**; short raised hip on the north slope |
| `M_B2` (+ eaves) | hip, ridge v −364.6, 38.21 | gable wall on the west rising above B1's hip end; hip end east (eave ~34.8 at u 145.6) |
| `M_B2_SouthShelf` / `M_B2_NorthLip` | 35.00 / 34.75 | |
| `M_B2_CrossN2` | ridge u 117.3, 38.25 | gable on the north wall above N2; raised hip down the south slope |
| `M_B2_CrossS2` | ridge u 135.2, 38.22 | gable on the south face above S2; raised hip on the north slope |
| `M_B2_Chimney` + `_FlueW` / `_FlueE` | 38.95 / 39.42 | brick chimney mass u 114.6–120.6, v −359.6…−357.6, directly behind the N2 gable |
| `M_B3` (+ eaves) | hip, ridge v −364.8, 39.88 | gable walls at both ends (above B2's hip and above the pavilion roof) |
| `M_B3_SouthEave` | flat 36.35 | eave strip v −375.8…−373 |
| `M_B3_NorthShelf` | 37.61 shelf + eave slope to 36.45 | NE part (u 165.4–183.6) only |
| `M_B3_CrossN3` | ridge u 156.6, 39.85 | gable on the north wall above N3; hip down the south slope |
| `M_B3_CrossS3` | ridge u 174.5, 39.85 | hips both ways (S3 is taller, so no gable): the south hip ends at ~37.4, the north hip at ~−358.4 |
| `M_B3_Chimney` | 40.44 | 5 × 2 m stack at u 154–159, v −359.5…−357.6 behind the N3 gable (the highest point, 40.5) |
| `M_EW` | gable, ridge along u at v −365.6, 37.9 | E-W roof from B3's east gable to a **gable on the east face (u 209.2)**, the end facing Hunt Library |
| `M_B4` | hip, ridge along v at u 198.9, 37.9 | N-S block; its hip ends project past the bar (to v −349.9 north, −380.4 south) |
| `M_N1` / `M_N2` / `M_N3` | curb hips, ridge along v at u 78.3 / 117.5 / 156.5: 32.05 / 33.7 / 35.5 | steep 0.40–0.43 margins (eaves 29.6 / 31.2 / 32.9), low 0.12–0.17 tops, hipped north ends |
| `M_S1` / `M_S2` | same form, ridges 32.1 / 33.8 at u 96.5 / 135 | hipped south ends (eaves 29.6 / 31.6); `M_S2_Chimney` 34.75 on the S2 ridge at v −385 |
| `M_S3` + `_Deck` + `_Ridge` + `_Gutter` | outer strips 34.9→35.8, deck 37.43, central ridge 38.5 | taller wing: low outer eave strips, a vertical step up to a flat deck, a low ridge along v at u 174.5, and a hip to the south (eave 34.9) |

**37 objects, 700 triangles.** SHADOW = COLLIDER = 700 (budgets 3k / 8k).

## 5. For the facade pass (to confirm from imagery)

- **Materials.** Expect buff/yellow Hornbostel campus brick (`MAT_Brick`, shared with Doherty and Hamerschlag) with terracotta/limestone
  trim, and red clay-tile hipped roofs (`MAT_RoofTile` is a placeholder colour). Confirm the tile colour and whether the
  0.12–0.17 wing tops are tile or membrane (they may be flat-seam metal).
- **Storeys.** Bar eaves are ≈ 17 m (B1, grade 16) / ≈ 16 m (B3, grade 20.5) above grade; wing eaves are ≈ 13 m. Read the
  floor lines and window module off Street View on Frew St and the Mall before drawing bays. Expect a raised basement on
  the downhill (west / south) parts.
- **Gables.** Six cross-gables/hips line up with the wings, each a candidate for a decorated pediment / end bay:
  north-wall gables over N1 (u 78.3), N2 (117.3) and N3 (156.6); south-face gables over S1 (96.5) and S2 (135.2); the east-face gable at u 209.2.
  Gable-wall steps between segments are at u 106.5 (B2 above B1) and u 145.6 (B3 above B2), and B3's east gable is at u 183.6.
- **Entrances.** Not confirmed. The hmdb marker is on the **east side** (the east pavilion faces Hunt Library across a ~17 m
  gap, grade 22.0). Mall-side entrances are likely in the courtyards between the north wings. Check imagery.
- **Courtyards (not massing).** The Mall-side courtyards (u 87–109, 126–148) have raw returns at 20.4–21.5 over a DEM of ≈ 17.3–19.6.
  These look like walk/terrace level over sunken areaways that the bare-earth DEM drops into. There is also a flat 23.0 strip, 3.5 m wide,
  at u 148–151, v −393…−385 in the S2/S3 yard (≈ 2.7 m above the DEM): a retaining wall, terrace or exterior stair. These belong to the
  landscape pass, or to small facade-pass parts if they are building steps.

## 6. Verify (`hero/verify.json`)

| Metric | Value | Target |
|---|---|---|
| `roof_residual_median_abs` | 0.10 m | ≤ 0.15 ✓ |
| `roof_residual_p95_abs` | 0.365 m | ≤ 1.0 ✓ |
| `roof_bias_median` | −0.085 m | |
| `cells_model_only_beyond_1m` | 0 | 0 ✓ |
| `iou_lidar_tolerant` | 0.8234 | ≥ 0.97 ✗ (raw) |
| neighbour+tree-masked tolerant IoU (`classify_cells.py`) | **0.9736** | ≥ 0.97 ✓ |

The 1124 lidar-only cells are: 982 rough tree-crown cells; 0 neighbour cells (Porter's OSM does not reach past Baker's lidar
wall); and 142 "solid" cells. Of the solid cells:
- ≈ 60 are dense smooth tree crowns with DSM 31–39 and h 11–21 m, all beyond the wing ends at v −334…−341 (Mall trees) and v −386…−398 (Frew St side).
  They are clearly not roof: the adjacent wing roofs are 29.6–33.8.
- ≈ 65 are grade-level items 2.5–8 m high: the Mall-side courtyard terraces / areaways and shrubs at u 89–108, 130–147 and 169–176, the S2/S3
  yard strip (§5), and a small tree east of the pavilion (u 209–214, v −379…−372). That tree's returns spread 25.5–31.5 m, so it is penetrable.
- ≈ 17 are the NE canopy at u 210–219, v −349…−356.

Suggested `--accept-iou` reason: "Mall and Frew St tree canopy (982 rough cells + ~60 dense smooth crowns beyond the wing ends, DSM 31–39 m
above 30–34 m wing roofs) and grade-level courtyard terraces/areaways (2.5–8 m) fill the 6 m buffer; tree-masked tolerant IoU 0.974,
0 model-only cells (src/classify_cells.py)". The review should re-run `classify_cells.py`.

## 7. Uncertainties

- The north ends of N1–N3 are under the Mall canopy. The −339.3 end line comes from roof-height returns under the trees, and the
  north hip / steep plane there (0.40–0.43) is assumed from the side margins.
- The bar eave overhang (§3) is inferred from the roof-edge lines, not seen.
- B3's north shelf and the cross-hip "raised hips" (+0.5 m over the main slope) are lidar-real (median |r| 0.02–0.08 m), but their
  purpose is unknown: dormers, roof monitors or skylight curbs? Check from the obliques.
- S3's step from the outer eave strips (≈ 35.7) up to the 37.43 deck is a 1.7 m vertical. It could be a parapet or a clerestory; check this.

## Facades (pass 2)

Script: `src/facades.py` (Blender, re-runnable, saves the file; run it after `massing.py`). It reads the block list from
`massing.py`, rebuilds `BAKER_HALL_FACADE_{NORTH,SOUTH,EAST,WEST}`, `BAKER_HALL_ROOFS` and `BAKER_HALL_TRIM_DETAIL`
(`cm_collide = 0`), and re-applies the massing edits from the constants, so repeated runs give the same result.

### Imagery survey (done this pass; viewed only, nothing saved)

The Chrome tab rendered this time. I used Google Maps 3D obliques from the Mall (looking SSW), from Frew St (NNE) and from above,
plus three Street View panoramas: Nov 2017 in the N1/N2 Mall courtyard, Nov 2017 on the east plaza facing the entrance, and
Nov 2024 on Frew St at the S2/S3 yard. Findings:
- **Brick** is a pale cream-buff (`MAT_BuffBrick`, the paler 0.80/0.72/0.56 variant). It has cast-stone plinths and belt courses
  and **deep bracketed eaves with green-painted cornices** (`MAT_CorniceGreen` fascia, `MAT_Soffit`).
- **Roofs** are pale grey standing-seam metal, not clay tile. Every pitched plane is `MAT_SeamRoofGrey` with ribs at 0.6 m.
  This corrects the massing placeholder in §5.
- **Wings N1–N3, S1, S2** have two tall storeys over a low plinth: big rectangular multi-light windows, a stone belt,
  then tall round-arched windows with fanlights on the upper floor. The end faces have 3 bays, matching Street View on the N2 end.
- **Bar courtyard walls** have three rows of rectangular windows plus a row of small attic lights in the frieze under the cornice.
  The Mall courtyard has a green door next to N1.
- **Cross-gables** over each wing axis are pediment gables with a small window (modelled as an oculus).
- **S3** has three rows of rectangular windows. Its hipped roof has a flat top, which matches the lidar deck and ridge.
- **East pavilion** (facing Hunt Library across the plaza): a central frontispiece with a pediment and **red-brick tympanum**, a
  **two-storey round-arched entrance** (glazed doors, transom, radial fanlight, brick intrados, keystone) between stone pilasters,
  tall windows either side, and a stone entablature under the attic lights. The hipped side blocks have round-arched
  ground-floor windows, rectangular first-floor windows and attic lights. The entrance is **at plaza grade** (herringbone paving, no steps).

### What was built

- **Eaves** (massing edit, as on Doherty): on every exposed eave side the wall moves in 0.9 m under a cap that keeps the
  full lidar roof. The cap has a dark soffit, a green fascia, and green brackets at 0.9 m pitch (several hundred). The bar's north strips
  between the wings (`*_NorthEave*`, `*_NorthLip`, `M_B3_NorthShelf`) are now **caps only**, so the bar's north brick face is at
  **v −356.6** (the 1.5 m eave, 2.5 m on B3, as §3 inferred). Pockets where a wing touches an inset side are filled.
- **Storey grid** per block. The datum is the median grade around the block (B1 17.4, B2 19.2, B3 20.7, pavilion 21.8,
  N1 16.6, N2 18.7, N3 20.1, S1 18.0, S2 19.8, S3 21.8). The floors step with the 6 m west-to-east slope.
  The ground-floor row rides up a sloping walk by up to 1 m. The styles are:
  - `wing`: rectangular row at +1.3 (2.9 m), arched row at +6.4, belt at +5.5, 5 m bays
  - `bar` (and S3): rows at +1.0, +5.0 and +9.0, 3.4 m bays, attic lights in the frieze
  - `pav`: arched ground row, rectangular first floor, entablature at +9.0, attic lights
  Window modules are shared mesh data in arrays: a brick surround 0.15 m proud as the reveal, dark glass, green sash bars,
  cast-stone sills and lintels. Arched windows add a stone archivolt and keystone.
- **East frontispiece** is hand-built: the arch (R 1.75, spring at grade +5.0), pilasters, entablature, pediment with a
  horizontal cornice and red-brick tympanum, and a low threshold. `SIGN_1` "Baker Hall" is a plaque north of the arch.
- **Doors**: there are four, at the measured sill grade with low walkable steps. Three are on the bar's north wall in each Mall courtyard,
  2.4 m east of the wing; only the N1/N2 one is seen in Street View and the other two assume the plan repeats. The fourth is on
  B3's south wall in the S2/S3 Frew St yard, and is also assumed.
- **Gables**: raking green cornices on every gable (cross-gables, the stepped segment gables, the party-wall gable above Porter
  and the east pediment). Oculi go only on the cross-gables over the wings.
- **Porter party wall** (u 68.6) is left as blank brick. For cover tests, Porter's OSM rings are shifted −7.7 m in u
  (`PORTER_SHIFT`) to land on the lidar party wall.

### Numbers

- **Triangles:** 34,192 (massing 988, facades about 15.5k, roof ribs 11.2k, trim/detail 6.5k), within the 60k budget.
  204 objects, 11 materials, one glass material (`MAT_Glass`).
- **Proxies:** SHADOW 988 / 3000 and COLLIDER 7,779 / 8,000. The collider is close to its budget; extra collidable parts will push it over.
- **Verify did not regress:** roof_residual_median_abs 0.097, p95 0.365, bias −0.082, `cells_model_only_beyond_1m` 0,
  iou_lidar_tolerant 0.8235 (raw; export still needs `--accept-iou`), neighbour+tree-masked 0.9733 (`classify_cells.py`:
  979 tree, 0 neighbour, 144 solid).
- **Street-level comparison renders** (`render_view.py`, EEVEE, eye at DEM + 1.6, lens 18 ≈ the Street View 90° FOV, under the
  render lock) were taken at the three panorama positions:
  - Mall courtyard: eye (20.4, −341.7), looking 195°
  - east plaza: eye (122.8, −410.9), looking 285°
  - Frew St: eye (45.0, −436.5), looking 15°
  - plus an aerial from the north

  Window counts, rows and arches, the courtyard door, the pediment oculi and the east frontispiece composition match the imagery.

### Open points for review

- The doors in the N2/N3 and N3/pavilion courtyards and in the S2/S3 yard are assumed (only the N1/N2 door was seen).
- The real S3 base on Frew St reads as a darker base storey with a railed terrace above. This is not modelled; S3 uses the bar grid.
- No attic row on S3: its eave sits only 12.7 m above its datum, so there is no room above the third row.
- The cross-hip "raised hips" (§7) were not resolved from the obliques. They are left as massing.
- The Hunt Library side banners are not modelled, since they are seasonal.
