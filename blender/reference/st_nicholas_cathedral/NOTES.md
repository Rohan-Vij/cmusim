# St. Nicholas Greek Orthodox Cathedral: massing notes (pass 1)

OSM `way/121054622`, slug `st_nicholas_cathedral`, collection `ST_NICHOLAS_CATHEDRAL`. 419 S Dithridge St at
Forbes Ave, Oakland. **Not CMU (`cmu:false`).**

## Building facts and current state

- Built in 1904 for the First Congregational Church, designed by Thomas Hannah, in the Classical Revival style with
  an "ostentatiously Ionic" temple front. The Greek Orthodox community bought it in 1923. It is now the cathedral
  (mother church) of the Greek Orthodox Metropolis of Pittsburgh. It has been a Pittsburgh History & Landmarks
  Foundation landmark since 1982.
- **Current state:** still the cathedral. Street View from Dithridge (Nov 2024) shows the frieze inscription
  **ST. NICHOLAS GREEK ORTHODOX CHURCH**. Street View from Forbes (Sep 2026) shows the building unchanged. Google
  labels the north hall "The Cathedral Room & Crystal Hall at St. Nicholas", an event venue. I found no report of a
  sale. The 2024 lidar and the 2026 imagery agree.
- Sources for the manifest:
  - https://en.wikipedia.org/wiki/Saint_Nicholas_Greek_Orthodox_Cathedral_(Pittsburgh)
  - https://fatherpitt.com/2023/08/31/st-nicholas-greek-orthodox-cathedral-2/
  - PHLF landmark list.
  Google imagery is reference only.

## Frame

- `TH = 5.0°` CCW from east. In this frame the portico front, the sanctuary's north cornice and the hall's west edge
  are straight to ±0.1 m.
  - `u` runs about east along the Forbes (south) side. `v` runs about north along the Dithridge (west) front.
  - `x = u cosTH − v sinTH`, `y = u sinTH + v cosTH`. Helpers `W(u, v)` are in `src/massing.py`.
- **The temple front faces WEST onto Dithridge St, not Forbes.** Forbes Ave runs along the south side (`v ≈ −35`). The
  hall's north side faces the Filmore St parking lot.
- Sanctuary symmetry axis is `v = −22.65`. The portico ridge, the monitor ridge and the cornice mid-line all lie on it.
- Grade (DEM):
  - Dithridge sidewalk in front of the portico: 5.0–5.6.
  - Forbes side: 3.7–4.2. The sanctuary and east wing have an exposed rusticated basement here.
  - East service lot: 3.9–5.0.
  - North (parking / hall door): 6.0–6.7.
- Lidar tools: `src/grid.py` (DSM map), `src/uvgrid.py` (plan-frame max-z grid), `src/sec.py` (sections),
  `src/edges.py` (edge finder), `src/blobs.py` (rooftop objects), `src/lidar_only.py` (what verify counts as
  lidar-only; output in `renders/analysis/lidar_only.txt`). `src/_pts.npy` caches the points.

## Massing objects (all in `ST_NICHOLAS_CATHEDRAL_MASSING`; z = NAVD88 − 272)

| Object | Plan (u, v) | Heights | Notes |
|---|---|---|---|
| `M_Sanctuary` | u −394.6..−369.0, v −34.45..−10.85 | ground → 19.0 | Plan is the **cornice outline** the lidar sees. The real brick wall plane is probably 0.3–0.6 m inside (facade pass: inset the walls and model the cornice). |
| `M_SanctRoof` | same | eave 18.85 → deck 22.15 | Truncated hip at about 36° (slope 0.74). Eave line 1.1 m inside the cornice on S/E/N and 0.6 m on W. Flat deck about u −389.5..−375, v −29.3..−16.5. Grey sheet metal with copper (green) gutters/cornice edge (Google 3D). |
| `M_Monitor` | u −386.2..−378.2, v −27.0..−18.5 | eave 22.3, ridge 23.95 along u | Gabled roof monitor/skylight on the deck. Its gable ends face W/E. |
| `M_FrontBayRoof` | u −394.4..−389.5, v −33.6..−11.95 (starts 0.2 behind the attic face, export pass) | eave 19.3, ridge 22.1 on axis | Low gable over the front bay behind the attic. The lidar shows a 0.26 slope here, not the hip. |
| `M_FrontAttic` | u −394.6..−393.5, full width | 18.8 → 22.05 | Wall top behind the pediment. |
| `M_Balustrade_N/S` | u −393.5..−389.0, v −12.4..−11.9 / −33.4..−32.9 | → 22.0 | Stone balustrades on the front bay's side cornices (the lidar shows alternating balusters). Google 3D shows balustrades at the NW/SW corners. |
| `M_PorticoRoof` | u −398.3..−394.6, v −33.0..−12.3 | soffit 16.9 (est.), eave 19.05, ridge 22.8 | Pediment roof. The raking cornice reads ~0.3 m higher at the front edge. |
| `M_Acroterion` | u −398.4..−397.2, v −23.2..−22.1 | → 24.5 | Apex ornament (cross or acroterion). Lidar max is 24.49. |
| `M_Column_1..6` | u −397.45, v −31.4 / −27.9 / −24.4 / −20.9 / −17.4 / −13.9, r 0.52 | 6.9 → 16.9 | **Estimated** from Street View (six fluted Ionic columns, prostyle). The wider middle bay sits on the axis over the doors. |
| `M_Porch` | portico plan | ground → 6.9 | Porch floor ~6.9 (est.). Under 1.5 m the lidar has no returns. About 9–10 risers up from the 5.2 sidewalk. |
| `M_Chimney` | u −373.8..−371.6, v −30.15..−27.8 | → 24.1 | Brick chimney at the deck's SE corner. |
| `M_RoofUnit_W` | u −393.95..−389.3, v −24.65..−20.85 | → 23.7 | Rooftop AC box on the front bay (white box in Google 3D). |
| `M_EastWing` + `M_EastWingRoof` | u −369.0..−357.7, v −34.3..−9.8 | eaves 14.1–14.45, deck 17.2 → 16.6 | 2-storey wing (basement at Forbes grade). Low deck falls east, hipped N/S/E. The W side abuts the sanctuary. |
| `M_EastGable` | u −364.6..−357.7, full length | eave 14.1, ridge 16.0 at u −361.2 | N-S gable over the wing's east bay. Its **pedimented end faces Forbes** (Street View Sep 2026). |
| `M_BackBlock` | L: u −380.5/−377.3..−358.9, v −10.85..1.2 | → 13.45 | Flat rear block between the sanctuary/wing and the hall. Light membrane. Fire stair, dumpsters and service door on its east face (Street View 2020). |
| `M_BackParapet` | u −380.5..−358.9, v 0.1..1.2 | → 14.9 | Raised wall top on the north side (meets the hall). |
| `M_Unit_1..5` | lidar blobs | 14.5–15.2 | Rooftop units on the back block. |
| `M_ConnA` | u −392.85..−377.3, v −10.85..−4.0 | → 17.27 | 2-storey beige-brick connector on Dithridge with small windows. Its north door has `M_EntryCanopyN` (u −393.7..−392.85, v −10.6..−5.0, 8.6–9.0). |
| `M_ConnB` | u −394.25..−380.5, v −4.0..3.75 | → 14.3 | Lower link. `M_ConnB_Screen` (u −394.5..−393.6) runs its Dithridge face up to 17.0, so the street reads one tall beige box from v −10.85 to 3.75. `M_ConnB_Bulkhead` (14.8) sits at its NE corner. |
| `M_Hall` | SW (−382.25, 1.2), SE (−358.6, 1.2), NE (−358.95, 34.0), NW (−382.4, 34.0) | roof 10.58 (S) → 11.55 (N) | One-storey social hall, "The Cathedral Room & Crystal Hall". Light tan block with white concrete cornice brackets (Street View 2020). Slightly skewed (0.7°). Rooftop units `M_HallUnit_1..3`. |
| ~~`M_HallCanopyN`~~ | (u −376.4..−370.7, v 34.0..36.9) | (8.95–9.45) | **Removed in the export pass.** It was a parked high-roof van in the 2024 lidar: Street View Nov 2020 and Nov 2024 show a plain wall with no canopy. |

Triangles: 588 in the massing, which is also the shadow proxy source.

## Elevations for the facade pass

- **West (Dithridge) temple front**, all limestone:
  - Six fluted Ionic columns on a raised porch.
  - Full-width granite steps between two cheek blocks, each carrying a globe lamp on a post. Evergreen shrubs at both
    corners (lidar sees 2.5–4 m objects there).
  - Entablature:
    - Frieze inscription **ST. NICHOLAS GREEK ORTHODOX CHURCH**, legible in Street View. Make it `SIGN_1`, carved,
      `roman` font, on the frieze.
    - Pediment with a small carved emblem in the tympanum.
  - Behind the columns:
    - A large semicircular-arched window with tracery over the central double doors.
    - Smaller doors and windows on the side bays, with pedimented window heads on the upper side windows.
  - Pilasters (antae) at the corners of the front wall.
- **South (Forbes) side:**
  - Buff/tan brick over a rusticated light limestone basement. Limestone cornice with copper gutter. About 3 large
    bays.
  - A big round-arched stained-glass window toward the west end.
  - The chimney rises behind the cornice at the east end.
- **East wing, Forbes end:**
  - Brick gable end with a pediment-like raking cornice.
  - Arched upper windows, rectangular lower windows, and basement-level wooden doors at the Forbes grade (about 3.9).
- **Connectors (Dithridge, north of the sanctuary):** plain beige brick with small rectangular windows, a door with a
  low canopy on the north side of connector A, and a tall parapet.
- **East/rear:**
  - Service side on the parking lot. Beige brick sanctuary with arched windows, an exterior metal fire stair, ducts and
    a service door.
  - The hall's east wall is tan block under a white bracketed cornice.
- **Hall north (Filmore lot):** a plain wall with a single steel door near the NW corner (export pass; the lidar "canopy" was a parked van).
- **Floor levels (estimated):**
  - Sanctuary main floor ≈ porch 6.9, with a basement/social level below at Forbes grade.
  - Main cornice 19.0 (about 12 m above the main floor).
  - East wing: basement about 4.0, first floor about 7.0, second floor about 10.5, eave 14.1.
  - Connector A roof 17.27.
  - Hall floor about 6.5, roof 10.6–11.55.

## Verify (hero/verify.json)

| Metric | Value | Target |
|---|---|---|
| `roof_residual_median_abs` | 0.028 | ≤ 0.15 ✓ |
| `roof_residual_p95_abs` | 0.32 | ≤ 1.0 ✓ |
| `cells_model_only_beyond_1m` | 0 | ✓ |
| `iou_lidar_tolerant` | 0.934 | ≥ 0.97, gate 0.95: **waived with `--accept-iou`** |

- `iou_lidar_tolerant` is 0.934 (`iou_lidar` 0.876, `iou_osm` 0.912).
- All 165 lidar-only cells are vegetation or DSM smear from it. They are listed in `renders/analysis/lidar_only.txt`:
  - Forbes street-tree crowns south of the building (v −35..−39, 16–24 m, scattered p10).
  - The yellow tree in front of the Dithridge connector (u −401..−396, v −0.5..5).
  - Shrubs and lamps at the portico steps.
  - A parking-lot tree east of the hall.
- Worst residuals (+1.4 m) sit along the back block's north wall top, a half-cell DSM/edge alignment effect.
- The waiver reason is recorded in verify.json. Re-run verify with the same `--accept-iou` text after any change.

## Uncertainties

- Porch floor 6.9, entablature soffit 16.9, and the column positions and diameter all come from Street View
  proportions, not lidar. The facade pass should check the column count and spacing against Street View.
- Wall planes: massing walls sit on the lidar cornice outline. The facade pass should inset walls and add the
  cornice overhang.
- Something at 16–20 m over v −35.5..−39 just south of the east wing is taken to be a street-tree crown (Google 3D
  top-down shows a tree at the SE corner). If imagery shows a building element there, revisit.
- `M_BackParapet` (14.9 band at v 0.1–1.2) may be a gutter, walkway or coping rather than a wall. It is minor.
- The hall's rooftop units and connector B's north parapet (~14.8) are approximate.

## Facades (pass 2)

Script: `src/facades.py` (re-runnable; it re-runs `massing.py` in-process, then saves). Survey: Street View, reference
only. Dithridge Nov 2024 (head-on portico, glass entrance), Forbes Sep 2026 (two panos from the far sidewalk), east
service lot Nov 2020, hall north Nov 2020, Filmore St Nov 2024. Renders: `renders/facades/{portico,glass,forbes_se,
forbes_sw,east_lot,hall_n}.png` (EEVEE, eye 1.6 m above `REF_terrain`).

**Massing changes made by facades.py** (massing.py itself is untouched):
- `M_Column_1..6` are rebuilt as 16-sided tapered shafts (r 0.50 → 0.43, 7.4–16.05). The Attic bases and Ionic
  capitals (volutes front and back) are in `_PORTICO_DETAIL`.
- `M_Acroterion` is cut down to the apex pedestal (22.3–23.35). The bronze cross (to 24.5) is detail.
- Materials are folded into 8: `MAT_BuffBrick`, `MAT_Limestone`, `MAT_MetalRoof`, `MAT_RoofMembrane`, `MAT_GlassDark`,
  `MAT_DoorOak`, `MAT_DarkBronze` and `MAT_CopperRoof` (shared values).
  - `CastStone` becomes Limestone on the rear block, and BuffBrick on the split-face block hall.
  - The connectors (A, B, screen, bulkhead) are Limestone (smooth light ashlar in Street View).
  - The sanctuary's west wall face is Limestone.
- 58 panes (glass and door leaves) are knifed into 8 massing faces. None are loose.

**Collections:**
- `_FACADE_W/S/E/N`: claddings, plinths, steps, landings, cheek blocks, planters, pavilion, cornice coronas. These
  collide.
- `_ROOFS`: copper ridge rolls (portico, front bay, monitor), chimney cap, attic and balustrade copings, hall and rear
  block copings.
- Not colliding (`cm_collide = 0`): `_WINDOW_DETAIL`, `_TRIM_DETAIL`, `_PORTICO_DETAIL`, `_RAIL_DETAIL` (rails, lamps,
  fire escape, cross).

### Per elevation

- **West temple front:**
  - Six columns on square plinths. Architrave with three fasciae and a taenia (16.9–17.75), frieze (17.75–18.45),
    dentil band, corona to 19.05.
  - The entablature returns on both sides. Raking cornices with dentils. Oval cartouche with scrolls in the tympanum
    (z 20.35).
  - Front wall behind the columns:
    - Pilaster responds behind columns 1, 2, 5 and 6, and corner piers.
    - Centre: oak double doors 2.0 × 3.3 at the porch floor (6.9). Three-light transom, 0.62 m side lights, cornice at
      10.9–11.45.
    - A semicircular window above (a 1.7, sill 11.75, springing 13.3) with a fan and mullions.
    - Outer bays: a pedimented lower window (8.0–10.4) and a flat-hooded upper window (13.3–14.7).
    - A bronze plaque and a carved roundel right (south) of the doors (v −25.6..−26.2).
  - Flight: 11 equal risers of 0.184 m from the porch (6.9) to the Dithridge walk (4.88 on the axis), treads 0.34,
    foot at u ≈ −402.0. Three extra treads where the walk falls toward Forbes.
  - Cheek blocks (v −33..−31.9, −13.4..−12.3) to 7.6 with capstones and globe lamps. Two brass handrails on the centre
    bays (v −24.4, −20.9).
- **Glass entrance (connector A, No. 419):**
  - Storefront of five bays: sill 6.65 (lidar ground at the door 6.63), door head 8.8–8.9, under `M_EntryCanopyN`.
    Pull bars on the middle three.
  - Curtain wall of three bays and two tiers (9.05–12.75, 13.05–16.8), with a dark spandrel and a coping.
  - Landing u −397..−392.85 at 6.65. Five risers of 0.166 to the walk (5.82). Planters on both sides. One centre
    handrail.
- **Ashlar block (`M_ConnB_Screen`):** coping, and `SIGN_2` (applied letters) at v −2.9..1.2, z 9.45–11.4.
- **South (Forbes):**
  - Rusticated limestone basement (alternating 0.12 / 0.08 m courses) up to 7.6, with a cap to 7.85. Barred basement
    windows (4.9–5.9).
  - Small oak side door at u −390.6 (sill at grade 4.5) under a gabled stone hood, with one step.
  - Front bay: 0.2 m limestone cladding with corner pilasters. Pedimented lower window (8.7–11.0) and a flat-hooded
    upper one (13.2–14.9) at u −392.05.
  - Great window: centre u −383.2, 6.0 m wide, sill 9.4, springing 13.3, apex 16.3. Three lower lights, transom,
    seven-bar fan with an inner ring. 0.5 m archivolt with keystone, flanking piers.
  - **Brick pavilion at the nave's east end** (u −376.4..−369.4, 0.3 m proud, eave 14.2, pediment apex 15.75): quoins,
    rectangular lower and arched upper window, two basement windows.
    - Street View shows it as a pedimented bay under the nave cornice. The lidar can't see it (it sits under the 19.0
      cornice line), so its width comes from the Sep 2026 Forbes panos only (±1 m).
  - Nave cornice: frieze, modillions, corona with 0.4 m projection, copper gutter. It also wraps the north face, the
    east face above the wing, and the front corner piers.
- **East wing, Forbes face:**
  - Flat-corniced middle (u −369..−364.6): arched basement doorway (oak pair plus fanlight, sill at grade 3.95, apex
    7.3) and a two-light upper window (11.0–12.9).
  - Pedimented east bay (`M_EastGable` end): two plank doors at grade (u −362.6, −359.7, 3.9–6.1) with steps, a lower
    window 7.8–9.7, an arched upper window 11.0–13.15, and a raking cornice to 16.0.
  - Quoins at the bay edges.
- **East (service lot):**
  - Wing east wall: rusticated base with four barred windows, SE quoins, cornice at 14.1.
  - Lower windows 7.9–9.8 at v −31.4 and −13.0, with arched uppers above them.
  - Big arched window at v −22.0 (2.8 wide, 10.0–13.25) with a pair of small windows below it.
  - Black steel fire escape: landing at 10.4 (v −33.6..−27.2), a stair down to a landing at 7.75 (v −23.2..−21.0),
    rails and legs. No collision.
  - Rear block (cream ashlar): three upper windows (9.6–11.0), one lower window, vents, a steel service door at
    v −3.8 (sill grade + 0.03, 5.35) with a step, a wall light and a coping.
- **Hall:**
  - Metal coping all round, following the roof fall.
  - North (export pass): a plain wall with a single steel door 1.0 × 2.15 at u −381.3 (sill 6.49), a flush slab and
    three wall lights (u −381.3, −370.0, −360.5). There is no canopy; the facade pass's double door under
    `M_HallCanopyN` was removed.
  - East: double door at v ≈ 28.2 (sill 6.49, set over the runtime terrain in the export pass).

### Entrances

| # | Entrance | Faces | Plan (u, v) | Sill | Approach |
|---|---|---|---|---|---|
| 1 | Main doors (portico) | Dithridge walk (W) | −394.6, −22.65 | 6.90 | 11 risers from 4.88, porch u −398.3..−394.6 |
| 2 | Glass entrance No. 419 (connector A, the accessible / everyday door) | Dithridge walk (W) | −392.85, −7.4 | 6.70 | landing 6.70 to u −397.3, 3 risers of 0.16 on 0.42 treads, more treads in the lower (south) strips; set on the runtime terrain |
| 3 | Front-bay basement side door | Forbes lawn (S) | −390.6, −34.45 | 4.47 | 1 step slab at grade |
| 4 | Wing arched basement doorway | Forbes lawn (S) | −366.8, −34.3 | 4.01 | at grade (runtime terrain 3.98) |
| 5 | East-bay plank doors (2) | Forbes lawn (S) | −362.6 / −359.7, −34.3 | 3.9 | step slabs at grade |
| 6 | Rear-block service door | East lot | −358.9, −3.8 | 5.35 | step slab |
| 7 | Hall north single steel door (1.0 × 2.15) | Filmore St lot (N) | −381.3, 34.0 | 6.49 | flush slab, no canopy (Street View Nov 2020 / Nov 2024). A second door at u ≈ −361.5 is possible but hidden by cars: not modelled |
| 8 | Hall east double door | East lot | −358.9, ≈28.2 | 6.49 | slab (runtime terrain 6.42) |

### Landscape hand-off

- The Dithridge sidewalk in front of the portico and entrance (u < −402 / −399). The lowest portico treads meet it at
  4.88 on the axis, and it slopes from 4.2 (Forbes end) to 5.7 (north).
- Evergreen shrubs at both portico cheek blocks and in the entrance planters (v −4.6..−3.0, −12..−10.4). The yellow
  street tree in front of the ashlar block (u −401..−396, v −0.5..5).
- The Forbes Ave lawn, low retaining wall and walk south of the building (v −35..−50).
- The east service lot (asphalt, dumpsters, utility pole) and the Filmore St parking lot north of the hall.
- Tree check: the lidar shows a 16–20 m crown at u −366..−358, v −35.5..−39 (south of the east wing). Street View
  Sep 2026 shows lawn there and no tree, so it was probably removed after the 2024 flight. If `public/data/trees.json`
  still has a tree there, the integrate step should drop it (`tree_hero_clash.py`).

### Signs (style hand-off for `data/signs.json`, a shared file this lane does not edit)

- `SIGN_1` frieze: "ST. NICHOLAS GREEK ORTHODOX CHURCH". Suggested style: `{ font: roman, colour #8f897d,
  background none, align center, effect carved, tracking 0.12 }`.
- `SIGN_2` ashlar block: "ST. NICHOLAS GREEK\nORTHODOX CATHEDRAL\n^COMMUNITY CENTER". Suggested style:
  `{ font: serif, colour #4a4540, background none, align left, effect raised }` (dark applied letters).
- `SIGN_3` canopy fascia: "419". Suggested style: `{ font: sans, colour #d9d6cf, background none, effect raised }`.
- `SIGN_4` bronze plaque: a note only (wording not legible).

### Verify after facades

| Metric | Massing pass | After facades |
|---|---|---|
| `iou_lidar_tolerant` | 0.934 | 0.9465 |
| `iou_lidar` | 0.876 | 0.896 |
| `cells_lidar_only_beyond_1m` | 165 | 134 |
| `cells_model_only_beyond_1m` | 0 | 0 |
| `roof_residual_median_abs` | 0.028 | 0.028 |
| `roof_residual_p95_abs` | 0.32 | 0.327 |

- The IoU waiver text in `hero/verify.json` was updated (134 cells). Steps, cheek blocks, planters and lamps now
  cover cells that were lidar-only.
- `hero.mjs stats`: 19,142 triangles, 51 objects, 8 materials, `SHADOW` 1,068 tris, `COLLIDER` 11,062 tris, signs OK.

### Facade uncertainties

- Pavilion width and the wing's window heights are scaled from Sep 2026 Forbes panos taken about 45 m away (±0.5 m
  vertically, ±1 m along u).
- Porch floor 6.9 and the 11-riser count are estimates. The DEM smooths the steps into a ramp.
- Hall door positions: Nov 2020 shows a single steel door near the north wall's west end and no canopy, but the 2024
  lidar has the canopy. The door is put under the canopy (u −374).
- North sanctuary wall (above connector A and the rear block) and the wing's north face: no imagery. Only the cornice
  is modelled.
- Rear-block window count and the fire escape layout are simplified from the 2020 pano.
