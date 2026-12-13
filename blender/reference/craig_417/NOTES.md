# 415-419 South Craig Street, Sushi Fuku (`craig_417`, OSM way/172661493): massing notes

The north 15.5 m of the **three-storey white-painted commercial block** at the SE corner of S Craig St and Forbes Ave,
on the **east side of S Craig St**. OSM tags: `building=retail`, `building:levels=3`, no name or address.

**Street numbers.** The OSM POI node for **Sushi Fuku** (`addr:housenumber=415`, unit 3708) falls inside this outline,
at G (2.3, -20.5). Street View (Sep 2026) shows the number **419** over the glass vestibule under the BANK OF AMERICA
sign, and the OSM Bank of America ATM node is inside our outline at G (1.9, -27.9). The wooden double door between them
has no number visible, but **417 S. Craig St.** is a published address with no storefront of its own. CMU's master
building list (2019) gives it map code **CC**, CMU Campus Design and Facility Development has its office at "417 South
Craig Street, 3rd Floor", and SCS lists "417 South Craig" Dean's Office space. Google's roof label for the block is
"Carnegie Mellon: Forbes/Craig Building". So this is **415-419 S Craig**: Sushi Fuku at 415, the upper-floor entrance at
417, the BoA ATM vestibule at 419. The **upper floors are CMU offices (leased, probably)**.

**`cmu` flag: the lane brief says `cmu:false`.** The 417 evidence suggests CMU occupies the upper floors. Whoever writes
the manifest should decide; I have not changed it. The ground floor is private retail.

## Neighbours

- **The block continues south** to Forbes Ave (v -44) under **one flat roof and one front parapet with no step**. OSM
  splits off **Starbucks** (way/1306720931, 425 / 428 S Craig per its tags) at the corner. The lidar cannot place the
  split. I put it at **v = -32.30** (`SPLIT`), on the north face of the wide ground-floor pier where the STARBUCKS
  COFFEE fascia starts. This is also OSM's split (v -30.39) moved by the same 1.9 m shift as OSM's north line.
  **A Starbucks hero must use the same line**, or the two roofs overlap or leave a gap (see Uncertainties).
- **North: Union Grill** (way/172662341, hero `craig_413`, one storey, roof h ~3.5 / Z ~8.9). Our north wall is
  craig_413's south wall line **v = -16.80**, put at **-16.79** (1 cm into 413, hidden under its roof). Our north wall
  shows above Union Grill's roof for its full depth: plain white-painted brick in Google 3D.
- **East (rear): Joseph Stern Building** (way/172661098, Hillel JUC, 4607 Forbes; roof h 10.6 / Z 16.0 for v > -26,
  h 11.5 / Z 16.9 for v < -26). Our rear wall stands 1.2-1.6 m above it. A no-return gap at u 16.1-16.9 along
  v -34..-26 suggests a narrow light slot or a dark flashing between the two parapets.
- **West: the S Craig St sidewalk**, falling from **Z 4.61 at the north end to 4.07 at the split**. There are street
  trees, a cast-iron lamp post in front of the 417/419 pier, utility poles, a trash can and a bike rack. None of it is
  the building.

Sources: USGS 3DEP 2024 lidar (ref.json). Google Street View Sep 2026, pano aNRG4N12... on the west kerb at about
G (-6.5, -28.8), heading 80-85, measured on the front plane. Google Maps 3D obliques at headings 0, 45, 90, 135, 225 and
270, plus a top-down view. CMU master building list 2019 and CMU CDFD contact page (417 address). OSM POIs: Sushi Fuku
node 14146067629, BoA ATM node 14146067628. All imagery was used for reference only. Nothing was saved or traced. I
found no architect or date. It reads as an early-20th-century commercial block (classical cornice, banded upper wall,
stone-faced storefront piers with leaded transoms).

## Frame

- Grid G is **the craig_407 / 411 / 413 grid**: origin O = (-266.0, -8.75), rotated 5.0 deg.
  u = dx cos + dy sin (+u = east, away from the street); v = -dx sin + dy cos (+v = north). **h = Z - 5.44.**
- **Front wall face u = 1.40.** Facade returns at h 4.5-7.5 are at u 1.41-1.53. The 411/413 street line is u 1.00:
  this block's upper wall is 0.4 m behind it, and its belt cornice and top cornice project in front.
- Outline (G, CCW): front S (1.40, -32.30), rear S (16.05, -32.30), (16.05, -25.60), jog (16.70, -25.60),
  (16.70, -24.55), (17.60, -24.55), rear N (17.60, -16.79), front N (1.40, -16.79). Front 15.5 m, depth 14.65-16.2 m.
- **World corners:** front S (-261.79, -40.81), rear S (-247.20, -39.53), jog (-247.78, -32.85) / (-247.13, -32.80) /
  (-247.22, -31.75) / (-246.33, -31.67), rear N (-247.00, -23.94), front N (-263.14, -25.35).
- Ground: lowest ring cell Z 3.96, so the **model base is Z 3.66**. Sidewalk Z 4.61 / 4.48 / 4.33 / 4.19 / 4.07 at
  v -17 / -20 / -24 / -28 / -32. The rear (Stern side) is Z 5.16 (N) to 4.28 (S).

## Massing (src/massing.py, collection CRAIG_417_MASSING)

| Object | Extent (G) | Z | Notes |
|---|---|---|---|
| `M_Main` | outline above | base 3.66, roof plane | walls straight up to the membrane. Roof plane h = 12.638 - 0.0194 u + 0.0152 v (lstsq over 2,573 returns, median abs res 0.030 m): **Z 17.74 at the NW corner, 17.28 at the SE corner**, drains SE. `MAT_PaintedMasonry` / `MAT_RoofMembraneLight` |
| `M_Cornice_W` | u 0.55..1.45, full front | **17.14 .. 17.82** | top cornice, projecting 0.85 m (returns from u 0.37-0.77, h p50 12.31-12.35). `MAT_CorniceGrey` placeholder |
| `M_Parapet_W` | u 1.40..2.30, full front | top **18.68** (h 13.24) | parapet / attic over the cornice (returns u 1.25..2.37, p50 13.18-13.25) |
| `M_Parapet_N` | u 2.25..17.60, v -17.30..-16.79 | top **18.06** (h 12.62) | over the Union Grill party wall (dh +0.47..0.58) |
| `M_Parapet_EN` | u 17.05..17.60, v -24.55..-17.25 | top 17.99 (h 12.55) | rear parapet, north part |
| `M_Parapet_ES` | u 15.45..16.05, v -32.30..-25.60 | top 17.91 (h 12.47) | rear parapet, south part |
| `M_Stack` | u 13.75..16.75, v -23.00..-21.60 | top **21.49** (h 16.05) | tall black exhaust stack / hood (returns h 15.0-16.1; the dark slanted object in Google 3D). `MAT_MetalDark` |
| `M_RoofRaise` | u 10.25..13.25, v -19.40..-17.25 | roof + 0.42 | flat raised slab against the north parapet (membrane) |
| `M_RTU_1` | u 12.10..13.85, v -30.80..-28.05 | roof + 1.31 | big unit, rear south |
| `M_RTU_2` | u 14.85..15.45, v -29.60..-27.80 | roof + 1.00 | against the rear parapet (one vent return at +1.9) |
| `M_RTU_3` + `M_Vent_1` | u 11.85..14.10, v -25.30..-24.30; vent u 12.40..12.90, v -25.40..-24.60 | roof + 1.04; vent + 2.25 | |
| `M_RTU_4` | u 14.35..15.35, v -25.05..-24.55 | roof + 0.99 | |
| `M_RTU_5` | u 15.60..16.60, v -25.55..-24.05 | roof + 0.74 | on the rear jog |
| `M_RTU_6` | u 13.50..15.75, v -21.60..-20.80 | roof + 1.35 | base unit beside the stack |
| `M_RTU_7` | u 13.60..14.60, v -20.80..-19.80 | roof + 1.29 | |
| `M_RTU_8` | u 6.60..9.60, v -20.60..-19.00 | roof + 1.30 | long unit, front half |
| `M_RTU_9` | u 7.75..11.60, v -24.20..-21.00 | roof + 1.30 | long unit, front half |
| `M_RTU_10` | u 11.35..13.35, v -22.55..-21.30 | roof + 1.11 | |
| `M_RTU_11` | u 5.50..6.90, v -18.20..-17.30 | roof + 0.85 | small, against the north parapet |

Unit tops are the roof plane at the unit centre plus the offset (p50 of the unit's 0.25 m cells), and bottoms are buried
0.15 m. **Triangles: 256** (shadow 256, collider 256). Materials: `MAT_PaintedMasonry` (0.80, 0.79, 0.76, as craig_407),
`MAT_RoofMembraneLight`, `MAT_CorniceGrey`, `MAT_MetalGrey`, `MAT_MetalDark`.

Not modelled: a **black roof hatch / skylight** at about u 4..6, v -26..-25.5 (Google top-down shows a dark box with a
shadow, but the lidar has no returns on it, so its height is unknown; the facade pass may add a ~0.6 m box); a gentle
cricket (+0.12..0.26) east of `M_RoofRaise`; the storefront belt cornice.

## Elevations (for the facade pass)

Floors: sidewalk Z 4.1-4.6. The **storefront belt cornice / entablature at h 3.5-4.5 (Z ~8.9-9.9)** projects to
u ~0.9 (returns from u 0.87). So the ground floor is ~4.5 m tall, and floors 2 and 3 are ~3.6 m each up to the cornice
bottom at Z 17.14. Cornice Z 17.14-17.82, parapet top Z 18.68.

- **West, the S Craig St front (u 1.40, v -16.79..-32.30).** From Street View, north to south, v measured on the front
  plane (±0.3 m):
  - **Ground floor:** cream / grey painted **stone-faced (rusticated) piers** carrying a moulded entablature. Over each
    bay is a band of **leaded / stained-glass transom lights** under the belt cornice.
    - v -16.8..-17.9: a narrow bay with a **dark red-framed door**, probably Sushi Fuku's entrance (about world
      (-263.09, -25.96)).
    - v -17.9..-22.1: the **Sushi Fuku** storefront. Dark-framed glazing, red **SUSHI FUKU** letters on the glass /
      fascia band, a blade or awning lip. `SIGN_` text = `SUSHI FUKU`.
    - v -22.1..-22.8: a pier.
    - v -22.8..-24.9: the **417 wooden double door** (varnished wood, glazed panels, transom), the upper-floor entrance,
      world (-262.53, -32.39). Lamp post in front of the next pier.
    - v -24.9..-25.8: a pier.
    - v -25.8..-28.9: the **419 vestibule**, a wood-framed glass door and glazing with "419" over it. A small white
      **BANK OF AMERICA** sign is on the entablature above (`SIGN_` text = `BANK OF AMERICA`), and the ATM is inside,
      world (-262.22, -35.87).
    - v -29.0..-32.1: a bay with a large window (a mural / decal behind the glass) and a single glazed door at its south
      end, behind a short black steel railing on the sidewalk (likely a step or areaway). Tenant not confirmed. It may
      belong to the Starbucks shop.
    - v -32.35..-33.64: the wide pier (Starbucks side of the split). The **STARBUCKS COFFEE** fascia letters start over
      it and belong to the Starbucks model.
  - **Floors 2 and 3:** white-painted brick with **horizontal banding** (channelled / rusticated courses) in the wall
    between windows, and **dark-framed one-over-one sash windows** with plain sills and lintels, some paired. Over our
    15.5 m there are roughly five window positions per floor: a pair over Sushi Fuku (v ~-18.5 and -20.5), a single over
    417 (v ~-24), a pair over 419 (v ~-27 and -28.5), and a single at v ~-31. **Re-measure from Street View**: the
    window spacing is my rough estimate.
  - **Top:** the projecting **cornice** (frieze band, dentils / modillions, grey-white) and the plain parapet / attic
    over it.
- **North (v -16.79).** A plain white-painted brick party wall above Union Grill's roof (Z ~8.9 up to the parapet,
    ~9 m), with no openings visible in Google 3D. The front cornice may return around the NW corner.
- **East (rear, u 16.05 / 16.70 / 17.60).** It shows only 1.2-1.6 m above the Joseph Stern roofs: parapet and coping.
- **Roof.** A light grey membrane (Google top-down) with the units in the table, the black stack, and the dark hatch.

## Verify (hero.py verify, blender/reference/craig_417/hero/verify.json)

- `roof_residual_median_abs` **0.027** (target 0.15), `roof_residual_p95_abs` **0.187** (target 1.0), bias -0.024,
  69 cells compared, `cells_model_only_beyond_1m` **0**.
- `iou_lidar_tolerant` **0.536** (gate 0.95): this needs a waiver at export. `src/audit.py` (output `src/_audit.json`)
  sorts the 346 lidar-only cells by side. **161 N** are Union Grill / 411 (way/172662341, 118 of them inside its
  outline). **82 S** are the same block's Starbucks part, the roof running on without a step (59 inside
  way/1306720931). **64 E** are the Joseph Stern Building (90 inside way/172661098, counting ring overlap). **39 W**
  are street trees / poles. Only 23 lie inside our OSM outline: 20 in the 1.9 m strip where OSM overlaps Union Grill's
  one-storey roof, and 3 at the street edge west of the cornice. None is part of this building. Suggested waiver:
  `--accept-iou "lidar-only cells are all neighbours: the block's Starbucks part continues the roof south with no step (way/1306720931), Union Grill way/172662341 (OSM's outline overlaps it by 1.9 m), the Joseph Stern Building way/172661098, and street trees (src/_audit.json); 0 model-only cells"`.

## Uncertainties

- **The Starbucks split (v -32.30)** is a judgement from the facade and the OSM shift, not from the lidar. If the
  Starbucks hero picks another line, move `SPLIT` here (one constant) so the roofs neither overlap (z-fight) nor gap.
- The tenant of the v -29..-32 window+door bay.
- The `cmu` flag (417 is a CMU address; see above).
- The upper-floor window positions (rough).
- The black roof hatch height (no returns).
- The north wall uses craig_413's constant v -16.80 line rather than the lidar's slight slant (-16.7 to -17.3).

## Scripts

- `src/prof.py [u0 u1 v0 v1 cell]`: writes `src/_pts.npy` (points in G) and prints a max-height map.
- `src/rtu.py`: edges, roof plane, rooftop-unit components, cornice / parapet heights, the rear step.
- `src/massing.py`: builds `CRAIG_417_MASSING`, runs the lidar check, saves the blend.
- `src/audit.py`: lidar-only cell audit, written to `src/_audit.json`.

## Facades (src/facades.py)

Re-runnable. It re-runs massing.py (no verify, no save), repaints `M_Cornice_W` with `MAT_TrimWhite` (the cornice is
painted white like the wall, not grey sheet metal), rebuilds every child collection of CRAIG_417 except the massing,
writes box UVs, runs the lidar check and saves. Backup of the pre-facade .blend: `src/_pre_facades.blend.bak`.

**Sources.** Google Street View, Sep 2026, for reference only (nothing saved or traced), all in one render-lock session.
Pano aNRG4N12... on the west kerb at G (-6.13, -28.87) (from its lat/lon), 7.53 m from the upper wall:
- heading 85 (square to the front), pitch +12, vertical fov 90: the whole front;
- heading 95: a check on the focal length (f 347.5 px on the 695 px screenshot; a 10 deg turn moved a feature 63 px);
- heading 50, fov 60: the north end, the Sushi Fuku front, the 417 doors and the 419 vestibule close up.

**How positions were measured.** Pixels were solved with the pitch: x = cx + f L / (d cos p + dz sin p), and the
matching formula for y. With the camera at Z 6.8, the cornice soffit lands at Z 17.12 (lidar 17.14). The 2nd- and
3rd-floor window rows give the same v to within 0.05 m, which confirms the fit. The rusticated pier on the Starbucks
side comes out at v -32.29..-33.71, so it starts exactly at the massing `SPLIT` (-32.30): the split line is confirmed.

**Corrections to the massing notes.**
- The "horizontal banding" is not across the whole upper wall. It is three **rusticated quoin strips** (alternating long
  and short blocks): one at the NW corner (v -16.79..-17.41) and two between window groups (v -22.03..-22.98 and
  -25.07..-26.12). The wall between them is plain painted brick.
- The upper windows are grouped 2 + 1 + 2, five per floor.

**WEST, the S Craig St front.** s = -16.79 - v.
- *Ground floor.* Stone-faced piers, painted cream-grey (`MAT_CastStone`), 0.30 m proud of the wall. They are
  rusticated, with every other 0.36 m course set back 0.025 m, and stand on a plinth. North to south:
  - corner pier, v -16.79..-17.10;
  - **Sushi Fuku door**: a red-framed glass door with a transom (`MAT_DoorRed`), v -17.10..-18.00;
  - a slim stone post;
  - the **Sushi Fuku window**, v -18.12..-22.15: three dark lights over a low dark bulkhead, under a stone band (Z
    6.95..7.40) that carries `SIGN_1` "SUSHI FUKU" (red letters in reality);
  - pier;
  - the **417 doors**, v -22.95..-24.95: varnished oak double doors (`MAT_DoorOak`) with tall glass panels, bottom
    panels and pulls, and a dark glass transom. This is the upper-floor entrance;
  - pier (a lamp post stands in front of it);
  - the **419 vestibule**, v -25.80..-28.95: an oak-framed glass door at its north end, with `SIGN_3` "419" on its
    transom, and oak-framed glazing with a mullion to the south;
  - slim pier;
  - the **mural window** (decal behind the glass), v -29.20..-30.95;
  - a slim post;
  - a **single glazed door** with a dark frame, v -31.10..-31.95;
  - the start of the wide pier at the split.
- *Over every bay.* A stone head band (Z 7.40..7.55). Above it, a band of leaded / stained-glass transom lights (Z
  7.55..8.45, `MAT_GlassLeaded`, with mullions every ~0.55 m and lead lines); over the 417 door the transom is dark
  glass. Above that, the entablature runs the whole front: fascia Z 8.45..9.45 with a bead, then a cornice ledge to Z
  9.90 projecting to u 0.87 (the lidar ledge). `SIGN_2` "BANK OF AMERICA" (a white panel) is on the fascia, v
  -26.15..-28.55, Z 8.72..9.22.
- *Floors 2 and 3.* Painted brick skin 0.12 m proud of the massing face, from Z 9.90 to the cornice soffit (17.14).
  - Five windows per floor at v (-17.64..-19.25), (-20.26..-21.82), (-23.22..-24.73), (-26.82..-28.55) and
    (-29.44..-31.13). Floor 2 runs Z 10.10..12.15 and floor 3 runs Z 13.65..15.90.
  - Each window has dark sashes in a light trim surround and sits on a stone sill. The first three are one-over-one;
    the pair over 419 and the mural bay has a centre mullion and a transom (2 x 2, as in the pano).
  - A grey recessed panel (`MAT_StonePanelGrey`) sits under each 3rd-floor window, Z 12.85..13.40.
  - The quoin strips are 0.04 m proud.
- *Cornice.* Bed moulding, 34 modillions under the soffit, a corona bead and a crown lip. The front parapet (massing)
  gets a stone coping.

**NORTH (above Union Grill).** A plain painted-brick party wall (the massing face). The NW corner quoins return onto it
from Z 9.90, above Union Grill's band (Z 9.77).

**EAST (rear).** Only the parapets show above the Joseph Stern Building. They get metal copings.

**ROOFS.**
- Metal copings on the north and rear parapets.
- Base flashing up the inside of the front parapet and along the south edge.
- The black roof hatch: u 4..6, v -26..-25.45, 0.20 m high. That height is an estimate, because the lidar has no
  returns on the hatch. At 0.45 m it pushed roof p95 from 0.19 to 0.26, so 0.20 is the most the lidar allows.
- Unit louvres and fan grilles (ROOF_DETAIL), and a hood band on the black stack.

**Entrances** (sill = REF_terrain at the doorway + 0.02; all face the S Craig St sidewalk, west):

| Door | v | World (door face) | Sill Z | Notes |
|---|---|---|---|---|
| Sushi Fuku (red frame, glass) | -17.10..-18.00 | (-263.12, -26.11) | 4.638 | single leaf, transom; stone threshold |
| 417 (oak double doors) | -22.95..-24.95 | (-262.56, -32.49) | 4.434 | upper floors / CMU offices; dark transom |
| 419 vestibule (oak-framed glass) | -25.80..-26.80 | (-262.35, -34.83) | 4.358 | Bank of America ATM |
| South door (dark frame, glass) | -31.10..-31.95 | (-261.90, -40.04) | 4.144 | flush paving slab in front, black railing |

Sidewalk REF_terrain: Z 4.61 at the north corner and 4.12 at the split. Every door is flush with the walk (thresholds
0.02 m), so there are no steps. The doors are recessed 0.26 m behind the pier faces.

**Landscape hand-off.**
- The cast-iron street lamp in front of the 417/419 pier, at about G (-0.3, -25.4), world (-264.0, -33.8).
- The street trees, utility poles, trash can, bike rack and "Land Oak" banner along the kerb.
- In front of the south door is a black steel railing, 1.0 m tall. It is modelled (cm_collide 0) on a flush
  stone slab, u 0.25..1.40, v -30.95..-32.28, world (-263.0, -39.6) to (-262.9, -40.9). In Street View it runs on
  south past the split, in front of the Starbucks part, so whoever models Starbucks should continue it.

**Not modelled / low confidence.**
- The leaded glass is one flat amber-olive material: the green garland pattern over 419 is not drawn.
- The mural decal is not drawn.
- The red SUSHIFUKU letters use the default sign style, because `data/signs.json` is a shared file.
- The rear has no imagery.
- The south end face at the split is a plain massing wall until a Starbucks hero is built against it.

**Triangles: 3,840** (massing 256, FACADE_W 1,646, TRIM_DETAIL 1,382, FACADE_N 288, ROOFS 72, ROOF_DETAIL 166,
SIGN_DETAIL 30). Collider 2,550, shadow 256. 12 materials. `hero.mjs stats` passes.

**Verify after the facades.** `iou_lidar_tolerant` 0.5377 (was 0.536), `roof_residual_median_abs` 0.026, `p95` 0.128
(was 0.187), `cells_model_only_beyond_1m` 0, model_max_z 21.49. The IoU still needs the waiver above.

Renders (WORKBENCH/EEVEE, renders/): `fac_front.png` (pano spot), `fac_north.png`, `fac_south.png`, `fac_door.png`,
`fac_aerial.png`.

**Export pass (2026-12-13).** The north wall now has windows (see REVIEW.md "Fixes after review"), the stack is grey,
the hatch is a 2.5 x 1.0 m sloped skylight, and the review's front details are fixed. 4,454 tris.
