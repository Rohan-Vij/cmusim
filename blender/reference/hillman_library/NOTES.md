# Hillman Library: massing notes (pass 1)

OSM way/121060908, slug `hillman_library`, collection `HILLMAN_LIBRARY`. University of Pittsburgh, 3960 Forbes Ave,
between Forbes Ave (north), Schenley Drive and Schenley Plaza (east) and the Posvar Hall complex (south).
**Not CMU: `cmu:false`.**

- 1968, Celli-Flynn & Associates (Pittsburgh). A brutalist limestone box of vertical fins on a stone-clad podium
  ringed by terraces. About 230,000 sq ft.
- 2017-2025 GBBN floor-by-floor "reinvention". The last phase added a **cantilevered, fritted-glass entry addition**
  ("stack of books") at the Forbes / Schenley Drive corner, with terraces, plazas, a green roof on the entry volume and a
  250 kW rooftop PV array. It opened 8 May 2025; ribbon cutting 19 Sep 2025; LEED Platinum. The addition holds the
  **new main entrance on Schenley Drive / Schenley Plaza**.
- Script: `src/massing.py` (re-runnable, saves the .blend). `HILLMAN_EPOCH=2024` builds the state the lidar saw, without
  the addition, for the lidar fit. **The saved .blend holds the full 2026 build.**
- Analysis helpers: `src/_roofmap.py` (character height map), `src/_an3.py` (profiles), `src/_comp.py` (roof
  components), `src/_edges.py` (frame angle fit), `src/iou_cells.py` (classifies IoU disagreement cells),
  `src/_pts.npy` / `_grid05.npy` (cached lidar).

## Frame

- World: X east, Y north, Z = NAVD88 - 272 m.
- Plan frame (all scripts): **TH = 18.95 deg** CCW from east. `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`
  (inverse `u = x cos + y sin`, `v = -x sin + y cos`). u runs ENE along Forbes, v runs NNW. TH was fitted on the
  lidar roof edges: N and S edges slope 0.00 deg at 18.95. The OSM outline is at 18.72 deg; use 18.95.
- Key corners (u, v) -> (x, y):
  - block SW (-814.75, -51.73) -> (-753.79, -313.51)
  - block SE (-752.60, -51.73) -> (-695.01, -293.33)
  - block NE (-752.60, 10.48) -> (-715.21, -234.49)
  - block NW (-814.75, 10.48) -> (-774.00, -254.67)
  - addition NE (L1) (-731.5, 19.7) -> (-698.25, -218.92)
  - addition SE (L1) (-731.5, -17.0) -> (-686.33, -253.63)
  - addition NW (-770.0, 19.7) -> (-734.67, -231.42)
  - addition east entrance, centre (-733.5, 1.0) -> (-694.07, -237.25)
  - Forbes ramp, low west end (-823.2, 16.6) -> (-783.98, -251.63)
  - Forbes ramp, high east end (-800.0, 16.6) -> (-762.03, -244.09)
- The west end of the podium (u -823) sits on the map's 40 m terrain pad (AOI edge x -760).

## Ground (bare-earth DEM, ref.json)

The site falls about 2.7 m from the NW to the SE:

| Where | (u, v) | Ground Z |
|---|---|---|
| Forbes sidewalk at the ramp's west end | (-823, 21) | 4.02 |
| Forbes sidewalk | (-800, 21) | 3.69 |
| Forbes sidewalk | (-770, 21) | 3.23 |
| Forbes sidewalk | (-740, 22) | 2.72 |
| NE corner plaza (Forbes x Schenley Dr) | (-725, 15) | 2.33 |
| plaza in front of the east entrance | (-728, 0) | 2.02 |
| Schenley Plaza side | (-728, -20) | 1.85 |
| SE | (-733, -45) | 1.40 |
| south (Posvar side) | (-780, -62) | 2.00 |
| west | (-827, -20) | 3.15 |
| SW corner | (-826, -60) | 2.62 |

Streets (public/data/streets.json): Schenley Drive centreline u -711, 10.4 m wide, so the west curb is at about u -716.
Forbes Ave centreline v 31.5, 11.1 m wide, so the south curb is at about v 26. The Forbes sidewalk runs v 19.7..26. The
plaza between the addition (u -731.5) and Schenley Drive is about 15 m deep.

## Massing objects (HILLMAN_LIBRARY_MASSING, 29 objects, 372 tris)

All values come from the lidar unless marked EST.

| Object | u | v | z | Notes |
|---|---|---|---|---|
| `M_Block` | -814.75..-752.60 | -51.73..10.48 | 9.60 (EST soffit)..25.62 | limestone fin block; 62.15 x 62.21 m, square |
| `M_Block_Base` | inset 2.0 m (EST) | | ground..9.65 | recessed glazed first floor under the fins |
| `M_Ring_S/N/W/E` | S v -48.4..-47.4, N v 5.9..6.9, W u -811.4..-810.4, E u -757.35..-756.35 | | 25.52..28.65 | 1 m roof screen wall, 3.3-3.7 m inside the roof edge |
| `M_Pent` | -803.4..-764.6 | -40.4..-1.4 | ..29.95 | central mechanical penthouse (flat, 29.86-30.0) |
| `M_Core_S` | -788.0..-779.5 | -47.4..-40.4 | ..28.82 | stair / lift head between the penthouse and the ring |
| `M_Core_N` | -788.0..-779.5 | -1.4..5.9 | ..28.84 | stair / lift head between the penthouse and the ring |
| `M_Deck_W` | -817.3..-803.4 | -32.0..-25.3 | 24.55..28.66 | roof house over the west stair tower and the block edge |
| `M_Equip_N` | -807.5..-788.0 | 1.5..4.75 | ..27.95 | equipment platform; the lidar there is mixed (25.7-28.3) |
| `M_Unit_1..5` | see script | | 29.85..31.0-31.3 | rooftop units on the penthouse |
| `M_StairW` | -820.8..-814.7 | -32.9..-19.3 | ground..24.75 | projecting stair tower on the west face |
| `M_Podium_W` | -823.2..-814.25 | -59.0..14.6 | ..5.58 | west terrace over the ground floor |
| `M_Podium_NW` | -815.25..-800 | 9.98..14.6 | ..5.55 | north-west terrace (top of the ramp) |
| `M_Podium_N` | -800..-770 | 9.98..18.6 | ..5.55 | north terrace; its north face is the stone podium wall on Forbes |
| `M_Podium_S` | -823.2..-736.8 | -59.0..-51.23 | ..5.50 | south terrace |
| `M_Podium_E` | -753.1..-736.8 | -51.33..-32.4 | ..5.50 | east (Schenley Plaza) terrace, south part |
| `M_Podium_E2` | -753.1..-740.6 | -32.4..-17.0 | ..5.15 | east terrace, north part (5.12-5.20) |
| `M_Parapet_W` | u -823.2..-822.85 | | ..6.50 | solid west terrace parapet |
| `M_Parapet_E` | u -737.15..-736.8 | v -59..-32.4 | ..6.40 | solid east terrace parapet |
| `M_Ramp_Forbes` | -823.2..-800 | 14.6..18.6 | 4.07 (west) -> 5.55 (east) | slope about 1:15 |
| `M_Add_G` | -770..-733.5 (EST) | -17.0..18.6 | ground..6.0 | addition ground floor, recessed under L1 |
| `M_Add_L1` | -770..-731.5 (EST) | -17.0..19.7 | 5.95..10.4 | addition first floor |
| `M_Add_L2` | -770..-730.0 (EST) | -12.0..21.5 | 10.35..15.9 | addition second floor, cantilevered prow, green roof |

The addition rings start at the old first-floor glazing line (u -754.6 / v 8.48) where they meet the old building.

## Lidar fit

2024 USGS 3DEP QL1 lidar, flown Apr-May 2024: before the addition went up. It sees the construction pit in the NE
quadrant.

**2024 epoch** (`HILLMAN_EPOCH=2024`, report in `hero/verify_epoch2024.json`):

- `roof_residual_median_abs` **0.05**, `roof_residual_p95_abs` **0.64**, bias -0.03. 2160 cells compared.
- `iou_lidar_tolerant` 0.8805, `cells_lidar_only_beyond_1m` 708, `cells_model_only_beyond_1m` 78.

**2026 build** (the saved .blend, `hero/verify.json`, verified with `--accept-iou`):

- Roof residual median **0.05**, p95 **0.64**.
- `iou_lidar_tolerant` **0.8061**, lidar-only 646, model-only **787**.
- The model-only cells are the 2025 addition. Lidar can't see it (it was built after the flight), so the IoU gate is
  waived with that reason.

The lidar-only cells are not Hillman (`src/iou_cells.py`, `hero/iou_cells_epoch2024.txt`):

- **About 410 cells**: a raised deck south of the south terrace (u -820..-728, v -60..-88, DSM 9-12 over ground ~2). It
  falls inside the 6 m verify band but outside every OSM outline. Posvar Hall's outline starts at v -88. It is probably
  the Posvar / Forbes Quadrangle plaza deck. **Review: confirm it isn't part of Hillman** (Google 3D shows a flat
  concrete deck with a teal rectangle south of the library).
- **About 100 cells**: Forbes Ave street trees along v 20-25 (DSM 6-8).
- **29 cells**: a structure at the NW corner outside OSM (u -829..-824.5, v 10.5..19.8, top 7.75). Possibly a stair or
  planter wall where the ramp starts, or a kiosk.
- **36 cells**: west, outside OSM (u -829.6..-824.5, v -46..-28, z 4.7-5.3). Low walls or planters.
- **31 cells**: the SE corner outside OSM (u -730..-727, v -38..-28, z 4.5).
- **14 cells**: construction kit in the 2024 NE pit (u -751..-746, v -8..-1).
- A crane mast at u -759, v -24..-31 reaches z 47 (2024 only).

Model-only in the 2024 epoch (78 cells): terrace cells where the terrace is 2.0-2.5 m over the DEM. The verify counts
model > 2.0 but lidar > 2.5, so these are real terraces.

## Elevations: materials, floors, modules

### Old block (1968)

- **Materials**: warm buff limestone (`MAT_Limestone`) on the fins, cornice band and podium wall panels. A rusticated
  stone base course (about 0.7 m) at the sidewalk. Dark glass (`MAT_Glass`) in the recessed slit windows between the fins
  and in the recessed first floor. Concrete (`MAT_Concrete`) on the roof screen ring, penthouse and stair tower (the
  tower is limestone-faced like the block: check in the facade pass). White or grey membrane roofs.
- **Floors (EST, Street View, consistent with the lidar terrace)**:
  - Ground floor about Z 2.0-2.3 (east plaza level). On Forbes it is half below the sidewalk: a ribbon of low windows
    in the podium wall at sidewalk level.
  - First floor about 5.6 (terrace level).
  - 2nd about 10.2, 3rd about 14.7, 4th about 19.2.
  - Roof structure about 23.7. Cornice / parapet top 25.62 (lidar).
  - About 4.5 m floor to floor.
- **Fin block**: 3 rows of windows (2nd-4th floors). Each bay has one tall narrow recessed window per floor. In the
  frontal Forbes view the windows read in staggered pairs. The fins run full height from the soffit (EST 9.6) to the
  cornice. A plain limestone band of about 1.6 m tops the facade above the top window row.
  - Fin module **about 3.3 m (about 19 bays per 62 m face, EST from the Sep 2026 Forbes Street View)**. The facade pass
    should confirm the count on all four faces.
  - Every few bays a fin continues down to the terrace as a column through the recessed first floor (columns at
    roughly 4-bay spacing).
- **Recessed first floor**: dark mullioned glazing set back (EST 2.0 m) behind the fin plane, terrace level to the
  soffit, on all four sides. It is visible on the north (Street View 2026) and as a dark band on the west and east
  (Google 3D).
- **Podium wall on Forbes (north face, v 18.6)**, bottom to top:
  - stone base course
  - a ribbon of ground-floor windows at sidewalk level
  - limestone panel band
  - metal railing on top along the terrace edge (lidar 6.5-6.7 at v 18.0-18.5)
  - Total wall about 2 m above the sidewalk, plus the railing.
- **Roof**:
  - 1 m screen ring at 28.65, about 3.5 m in from the cornice.
  - Big central penthouse at 29.95 with dark louvre or window panels in its walls (Google 3D).
  - Two lift / stair heads at 28.8 north and south of the penthouse, on the u -784 axis.
  - West roof house at 28.66 over the stair tower.
  - Rooftop units at about 31.2.
  - Since 2025 there is also a 250 kW PV array (location not seen; probably on the penthouse or the main roof).
- **West stair tower**: a solid limestone or concrete shaft standing out 6 m from the west face, 13.6 m wide, top
  24.75 (just under the cornice).

### 2025 glass entry addition (all EST)

The lidar predates it. The plan comes from the 2024 construction-pit edges (u -752.6..-731, v -17..+19.7), the OSM
east edge (u -731.5), Sep 2026 Street View (Forbes, the NE corner) and published photos (Pitt News, University Times,
Archello, Dezeen).

- **Form**: three storeys of stacked glass volumes ("stack of books"), floors shifted against each other.
  - The ground floor is a recessed glass storey under the L1 volume: entrance doors on the plaza (east) side and at the
    NE corner.
  - L1 projects east and north over it.
  - L2 cantilevers further north as a sharp prow over the Forbes / Schenley corner, and pulls back from the south end.
    The L1 roof there (v -17..-12, Z 10.4) is a patio.
  - The roof at 15.9 is green (`MAT_GreenRoof`); the open-air "third-floor patio" is on the addition roof.
- **Glass**: blue-green fritted glass (`MAT_GlassBlue`) with thin white horizontal floor-edge bands and white
  soffits.
- **Lettering**: "HILLMAN LIBRARY" in silver letters on the glass band above the east entrance, at the top of the
  ground floor. Use a `SIGN_` panel with `text` = `HILLMAN LIBRARY`.
- **Uncertain** (the review should check against Sep 2026 Street View):
  - the Forbes-wing west end (u -770 +- 4)
  - the cantilever depths (L2 north to v 21.5, east to u -730)
  - the floor levels: G 2.3 / L1 6.0 / L2 10.4 / top 15.9
  - the south end (v -17)

## Entrances and the street connection (priority)

1. **Main entrance (new, 2025)**: the east face of the addition, facing Schenley Plaza / Schenley Drive, centre about
   (u -733.5, v 1) -> (x -694.1, y -237.3).
   - **Level entry from the plaza at Z about 2.0-2.3.** Glass doors in the recessed ground-floor glazing under the L1
     cantilever (about 2 m deep, so the doors sit under a canopy).
   - "HILLMAN LIBRARY" lettering above.
   - A second set of doors at the NE corner (Forbes x Schenley Dr) opens onto the corner plaza (Z 2.33).
   - The plaza (u -731.5..-716) is paved, with young street trees and black lamp posts, and runs to the Schenley Drive
     curb and the crosswalks at the Forbes / Schenley / Bigelow intersection. It is the landscape pass's job, but the
     sills must sit on it: **the ground-floor sill follows the plaza, about 2.3 at the north and 2.0 at the centre**.
2. **Forbes entrance (terrace level, first floor Z 5.6)**:
   - From the Forbes sidewalk, the **accessible ramp** `M_Ramp_Forbes` starts at the sidewalk near the NW corner
     (u -823, Z 4.07) and rises east along the podium wall to the north terrace (u -800, Z 5.55), about 1:15.
   - The ramp has a metal / glass guard rail on its sidewalk side, and a "Hillman Library open: enter at Forbes ramp"
     sign stood there during construction.
   - Doors: in the recessed first-floor glazing on the north terrace. EST around u -785..-772, the old entrance-canopy
     bay; the 2024 lidar shows a two-level canopy at u -776..-762, v 11..17.5, Z 10.4 / 9.3, which the addition
     replaced at its east end.
   - The facade pass should give this bay doors and a canopy or soffit, and make sure the player can walk from the ramp
     across the terrace to the doors (the terrace is the podium top at 5.55; the railing goes on the terrace edge, not
     across the ramp landing).
   - If a stair from the Forbes sidewalk to the terrace exists (not seen), it would be at the east end of the north
     terrace by the addition.
3. **East terrace (Schenley Plaza side)**:
   - Terraces at 5.15-5.5 run along the old block's east face south of the addition, 3.3-3.7 m above the plaza
     (1.4-1.9). The parapet line is u -736.8, top 6.4.
   - **No stair from the plaza up to this terrace (review, corrected).** The only plaza-to-terrace stair (Jul 2019
     Street View, a pre-construction photosphere) was a wide monumental stair at the north end of the east face, where
     the 2025 addition now stands; Nov 2024 shows a continuous parapet south of the addition. The east terrace is
     reached from inside and from the north / west terraces. Under it is a deep arcade at plaza grade (export pass).
   - The patio on the L1 roof (Z 10.4) is reached from inside.
4. **West and south**: terraces at 5.5-5.6 with a solid parapet on the west (6.5). No public entrance seen. The west
   stair tower probably has an exit door at grade on its west face (not seen). The south faces the Posvar plaza deck
   (z 9-12), which may bridge to the south terrace: review.

## Sources

- 2024 USGS 3DEP lidar (ref.json); OSM way/121060908 v21 (outline source "Bing", pre-addition).
- Google Maps 3D obliques at 8 headings plus top-down: pre-construction imagery. Google Street View Sep 2026 (Forbes Ave,
  NE corner), Nov 2024 (Schenley Dr, steel frame of the addition). Reference only, never saved.
- Pitt News, "Hillman Library renovations complete" (11 Aug 2025).
- Dezeen, "GBBN revamps and extends brutalist Hillman Library in Pittsburgh" (17 Apr 2026).
- GBBN project page (gbbn.com/?p=23322).
- University Times / Archello photos of the addition (Google Images, reference only).

## Uncertainties

- Everything about the addition (see above). It is the largest risk to the IoU and to faithfulness; the lidar can't
  check it.
- Fin-block soffit height (9.6) and the first-floor inset (2.0 m) come from one frontal Street View, not the lidar.
- The fin module and count (about 3.3 m, about 19 bays per face).
- Forbes entrance door position; whether stairs connect the east terrace to Schenley Plaza.
- The raised deck south of the south terrace: assumed to be Posvar Hall's (not modelled).
- `M_Equip_N` is a simplification of a mixed 25.7-28.3 lidar area.

## Facades (pass 2)

Script: `src/facades.py` (re-runnable: it re-execs `massing.py` without saving, then builds the facade collections and
saves). 95 mesh objects, **7,302 triangles**, 8 materials (`MAT_Limestone`, `MAT_Concrete`, `MAT_RoofMembrane`,
`MAT_Glass`, `MAT_GlassBlue`, `MAT_GreenRoof`, `MAT_MullionDark`, `MAT_WhiteMetal`). `MAT_Paving` from the massing is
folded into `MAT_Concrete` to stay at 8. Shadow 396 / 3000, collider 3,610 / 16,000.

Imagery (reference only, nothing saved or traced): Street View Sep 2026 at Forbes Ave head-on to the block
(3960 Forbes), oblique from 3970 Forbes, the Forbes / Schenley Dr corner (4049 Forbes) and the west end
(3952 Forbes); Nov 2024 at 221 and 243 Schenley Dr (the addition's steel frame, the old east face and terrace).

### Old block (1968)
- **Pleated limestone wall.** It isn't flat fins. Each face is a row of vertical V folds: ridges on the lidar line,
  valleys **D = 0.9 m** back. There are **21 modules per face (2.96 m)**, counted head-on from Forbes: about 10.5
  from the view axis at u -785 to the NW corner. The massing note had 19 at 3.3 m. Each slanted face carries one
  narrow slot window per storey beside the valley, so the windows read in pairs head-on and as a single staggered
  row from an angle, as on site.
  - Windows (dark `MAT_Glass`, dark sill strip): 2nd floor 11.0-14.3, 3rd 15.5-18.8, 4th 20.0-23.3.
  - Bands on the full outline: soffit band 9.6-10.4 and top band 23.6-25.62.
  - `M_Block` is now three massing boxes: `M_Block` (top band, the roof), `M_Block_SoffitBand` and `M_Block_Core`
    (set back 0.9). The roof and outline are unchanged.
  - Pleats are left out where the addition hides them (N face u > -770 and E face v > -12, below 15.9; E face
    v -17..-12, below 10.4) and behind the west stair tower.
- **Recessed first floor** (glazing 2.0 m behind the fin line):
  - dark mullions on the half-module grid
  - clerestory transom at 8.7
  - limestone-clad columns every 3 modules (8.9 m), seen head-on on Forbes
  - **The terrace floor now runs in under the soffit to the glazing line on all four sides**
    (`F_Terrace_UnderSoffit`), so the terrace is walkable up to the first-floor doors.
- **Forbes podium wall** (v 18.6, u -800..-770), bottom to top:
  - stone base course, stepped every 3 m to follow the sidewalk grade (3.69 -> 3.23)
  - ribbon of ground-floor windows at grade +0.62..+1.0
  - stone panels up to the terrace, with a coping
  - dark metal railing on the terrace edge (1.07 m)
- **Ramp wall**: a ribbed precast upstand on the ramp's inner side (v 14.3..14.6, u -829..-800, top 6.45). Its
  free-standing west end (u -829..-823.2, west of the ramp foot) carries the **"HILLMAN LIBRARY"** lettering
  (`SIGN_2`), as in the Sep 2026 Street View.
- **East (Schenley Plaza) podium**:
  - ground-floor glazing in bays between concrete columns (about 6 m)
  - fascia band under the terrace, carried up as the parapet face on the south part
  - railing on the east terrace's north part (5.15)
  - On site this is a recessed arcade under the terrace. Here it is modelled on the massing face (see the open
    items below).
- **West stair tower**: a limestone coping. The terrace-level exit door on its west face is **EST** (not seen).
- **Roof**: dark louvre panels on the four penthouse walls. Not modelled: the PV array (location not seen).

### 2025 addition
- White mullions every about 1.5 m on G, L1 and L2, with heavier corner mullions.
- White slab-edge bands: the L1 band is also the sign band, plus the L2 band and the L2 parapet/coping.
- White soffits under the L1 and L2 cantilevers.
- Dark base strip at grade, stepped every 1.5 m.
- Railing on the L1 roof patio (z 10.4), on its south and east edges.
- Not modelled: the L2 north cantilever's sloped underside. It's a flat white soffit at 10.3, because the massing L2
  box isn't changed.

## Entrances (pass 2, as built)

| Entrance | Faces | Where (u, v) -> (x, y) | Sill | Grade outside | What is modelled |
|---|---|---|---|---|---|
| **Main entrance** | Schenley Plaza / Schenley Dr (east) | (-733.5, 1.0) -> (-694.07, -237.25) | 2.14 | 2.04-2.10 | White portal standing 0.35 m proud. Two pairs of glass doors (4 leaves, dark stiles, push bars). Transom glass. Concrete landing under the 2 m L1 overhang and 1.5 m beyond (top 2.14, lip <= 0.1). 3 soffit downlights. `SIGN_1` "HILLMAN LIBRARY" on the L1 band above it. |
| **NE corner doors** | Forbes / Schenley corner plaza (north) | (-736.6, 18.6) -> (-702.71, -221.58) | 2.79 | 2.65-2.75 | One pair of glass doors, white portal, transom, landing slab to v 20.9, 2 downlights. |
| **Forbes terrace doors** | North terrace, reached by the Forbes ramp | (-775.15, 8.48) -> (-735.88, -243.67) | 5.55 (terrace) | ramp 4.03 -> 5.55 | Two pairs of glass doors in the recessed first-floor glazing, between the columns at u -779.2 and -770.4. Dark head and jambs to the transom. 3 downlights in the soffit. Walk: Forbes sidewalk -> ramp foot (u -823.2, z 4.03) -> ramp, 1:15 -> north terrace at u -800 -> south across the terrace and in under the soffit -> doors. |
| Forbes ramp | Forbes Ave sidewalk | foot (-823.2, 16.6) -> (-783.98, -251.63); top (-800, 16.6) -> (-762.03, -244.09) | 4.03 -> 5.55 | 3.98-4.07 at the foot | Massing ramp. Guard on the sidewalk side (posts, top and bottom rail; the real infill is glass), handrail on the wall side at 0.86 m, ribbed upstand wall. |
| West stair-tower exit (**EST**) | West terrace | (-820.8, -26.1) -> (-767.84, -291.20) | 5.58 | terrace | Solid dark door. Not seen. |

No loading dock or service door was seen on the Forbes or Schenley sides. It is probably on the south (Posvar) side,
which has no Street View.

## Landscape hand-off

- **Schenley Plaza forecourt** (u -731.5..-716, v -17..19.7): paving from the main-entrance landing (u -733.5..-730,
  v -1.9..3.9) to the Schenley Dr curb (u about -716) and the crosswalks at the Forbes / Schenley / Bigelow corner.
  Young street trees and black lamp posts.
- **NE corner plaza and the Forbes sidewalk** (v 19.7..26): wide concrete paving with the red bus-lane / crosswalk
  paint, street trees, a Pitt wayfinding totem and a bench by the north face of the addition.
- **Ramp mouth (review defect 5a):** the ramp's only way on is its west end (u -823.2, v 14.6..18.6, z 4.03); the
  guard closes its sidewalk side. Keep u -830..-823.2 x v 14.6..19.7 as level paving flush with the sidewalk
  (DEM 4.0-4.1). Shrubs (the lidar's 7.75 tops at u -829..-824.5) go south of the lettering wall (v < 14.3) or on the
  terrace, never across the ramp mouth.
- **North terrace:** planters at about u -780..-770 must leave a path of at least 2 m from the ramp landing (u -800)
  to the terrace doors (u -777.3..-773.0).
- **East arcade:** its floor is the plaza grade (DEM 1.1-1.9); pave it with the plaza.
- **No east-terrace stair** (review defect 5b): the old monumental stair was replaced by the addition. Don't add one.
- Low walls and planters outside OSM: west (u -829.6..-824.5, v -46..-28, z 4.7-5.3) and SE (u -730..-727,
  v -38..-28, z 4.5).
- The raised deck south of the south terrace (Posvar plaza, z 9-12).

## Facade open items for the review

- Module count (21 per face) and pleat depth (0.9 m): from one head-on Street View, ±2 modules.
- East podium: on site it's a deep arcade (columns in front of glazing set well back under the terrace). Here it's
  glazing and columns on the massing face.
- The glass element seen beyond the NW corner from 3952 Forbes, much lower than the cornice: possibly the west stair
  tower reclad in glass, or a neighbour. The model keeps the lidar stair tower (limestone, top 24.75).
- The L2 north cantilever's sloped soffit; the PV array; the Forbes ramp guard's glass infill (left out so the
  model stays at 8 materials).
- Verify after facades (2026 build, `--accept-iou`):
  - roof median 0.05, p95 0.64 (unchanged)
  - iou_lidar_tolerant 0.8069 (was 0.8061)
  - lidar-only 634 (was 646)
  - model-only 796 (was 787; mostly the arcade columns and the ramp wall outside OSM)

## Export pass (fixes after review)

- **L2 canted prow** (`massing.py` `l2_solid`, `L2_NW/NE/SE`, EST from Sep 2026 Street View 3970 Forbes h150 and
  3945 Forbes h185-215): north edge (u -770, v 19.9) -> (u -729, v 24.0), east edge u -730 (v -12) -> u -729 (v 24).
  Underside flat 10.35 over L1, raked over the cantilever up to 11.0 at the prow tip (white soffit 2 cm under it).
  The prow is over the Forbes sidewalk (v 19.7..26), underside >= 10.35.
- **Glass and frames:** `MAT_GlassBlue` (0.30, 0.37, 0.37), roughness 0.10; the addition's verticals are
  `MAT_MullionDark`, 0.05 m (corners 0.10 m); white only on the soffits, slab edges (L1 0.35 m, 0.52 m backer behind
  `SIGN_1`) and the coping.
- **West stair tower:** massing walls `MAT_Concrete`; glass 6 cm proud on W/N/S from 8.18 to 24.35, dark floor lines at
  10.2 / 14.7 / 19.2, verticals about every 1.5 m, grey panel base at terrace level with the EST door, grey coping
  24.35..24.77 (no z-fight with the 24.75 roof).
- **East arcade:** `M_Podium_E/E2` are now 1.0 m terrace slabs at full depth (`*_Slab`) over ground-floor boxes set back
  3.5 m (u -740.3 / -744.1); square columns at the face from the DEM to the slab; glazing with mullions, head and sill
  on the set-back face; the arcade floor is the plaza DEM.
- **West podium wall:** stone base course stepped every 3 m with the grade, ribbon of ground-floor windows at grade
  +0.62..+1.0, and a coping on the parapet.
- **Door landings:** main and NE landings slope over their outer 0.5 m from the sill to the grade on the front and
  both sides (`pad()`); the NE landing ends at v 19.8 under the L1 overhang.
