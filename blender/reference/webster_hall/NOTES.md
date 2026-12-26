# Webster Hall, `webster_hall`: massing notes (pass 1)

OSM `way/44157445` ("Webster Hall", 4415 Fifth Ave, building=apartments, building:levels 9, colour beige). **Not CMU**
(`cmu:false`). The user calls it "Webster apartments". Only this outline is in scope. The **Webster Hall Parking
Garage** (`way/103686985`) is a separate building north of the outline's north edge and is **not** modelled.
**Bellefield Towers** (`way/104205387`, the curved tan block of the Community of Reconciliation) stands 2-5 m west of
the west wall, with a low covered passage in the gap between them (see below).

The "5 parts" in `public/data/buildings.json` are the procedural pipeline's automatic lidar height steps
(`way/44157445#auto0..4`, tops 17.5 / 20.5 / 25.5 / 40.5 / 49.6), not OSM `building:part`s. OSM has no parts here. Checked
against the lidar, they line up with the massing levels below: court 15.9-20.4, rear block 25.4, ledge 39.8 and attic 49.4.
OSM `building:levels=9` is wrong: the building has 12 storeys. The pipeline already flags the mismatch.

## Facts (published + Google 3D)

- **Architect:** Henry Hornbostel, **1926**. It was built as luxury bachelor apartments, then soon became a grand hotel (the
  1937 Pitt archive photo labels it "(Hotel) Webster Hall"), and is apartments again today ("Webster Hall Apartments").
  Franklin Toker, as quoted on Father Pitt, says Hornbostel wanted the building to face Fifth Ave with a long vista back from the street.
- **12 storeys** (counted in Google 3D on the Fifth Ave front):
  - a **2-storey rusticated limestone base**, with a central double-height round-arched entrance and a canopy;
  - a 7-storey buff-brick shaft with vertical brick piers between window bays, whose bays finish in round arches under the cornice;
  - a big projecting **verdigris copper cornice** over the 9th storey;
  - a **3-storey attic set back** behind the cornice, with paired windows and a lighter top cornice.

  The bar's rear has a square **tower** (elevator/stair) that rises about 7 m above the attic. A red-brown brick
  **chimney stack** runs up the court face of the west wing.
- Sources for the manifest:
  - https://fatherpitt.com/2014/01/16/webster-hall-2/
  - https://digital.library.pitt.edu/islandora/object/pitt:715.3736474.CP (1937 photo, "(Hotel) Webster Hall")
  - https://phlf.org/category/architecture-architects/page/30 (Hornbostel works list)
  - USGS 3DEP lidar (2024)
- Google imagery is reference only (8 obliques, top-down and a low oblique of the front, 2026-12-06).

## Frame and lidar

World frame: X east, Y north, Z = NAVD88 − 272. There is no single grid, because the plan has three directions:

| Direction | Angle (CCW from east) | Faces |
|---|---|---|
| Fifth Ave bar | **5.47°** | S attic 5.50, S cornice 5.45, bar court face 5.43 |
| West wing / west party wall | **108.9°** | cornice 108.66, wing attic face 109.40, wing court face 109.11 |
| East wing / N Dithridge St | **114.6°** | cornice 114.76, attic face 114.55, court face 114.59 |
| Rear block | **22.0°** | parallel to the OSM north line (OSM 21.96; lidar NW face 21.99, SE edge 22.73) |

The plan is a trapezoidal **U**. A bar runs along Fifth Ave. Two wings follow the side lines, and they are not parallel:
the court widens to the north. The rear block closes the U on the north lot line.

Every line is a least-squares fit through the outermost return per 1 m slice (`src/facefit.py`, median |r| 0.03–0.10 m).
Levels are `src/zstat.py` medians in boxes. `massing.py` builds everything from named lines (`line`, `shift`, `X` =
intersection), so a facade or fix pass can move one line and every corner follows. `shift(L, d)` moves a line to its
**left**. For `S_*` (5.47°) and `E_*` (114.6°) lines, left is inside. For `W_*` (108.9°) lines, left is outside.

Ground (DEM) is 9.65–10.8: Fifth Ave 9.65–10.0, rising to about 10.7 at the north lot line. Bases are the DEM minimum under
each part − 1.0.

## Massing objects (`WEBSTER_HALL_MASSING`, 25 objects, 452 tris)

| Object | Plan | z | Notes |
|---|---|---|---|
| `M_Shaft` | U ring: SW (−507.18, 207.32), SE (−446.55, 213.12), E wing N end outer (−470.66, 265.79) / inner (−480.19, 261.42), court SE (−463.06, 224.01), court SW (−501.04, 220.37), W wing N end inner (−511.69, 251.49) / outer (−521.19, 248.24) | to **39.80** | storeys 1–9. Walls are 0.9 m inside the cornice edge (the facade pass should confirm the projection). The east wing's N part (y 249–264) stops at this ledge level and has no attic |
| `M_CorniceS/E/W` | 1.7 m band in from the cornice outer lines on the three street faces | 39.0–**40.45** | copper cornice. Crown returns are 40.3–40.55 on the ends and 40.1–40.25 on Fifth Ave |
| `M_AtticBar` + `M_ParapetBar` | (−505.84, 208.74) (−448.39, 214.24) (−453.29, 224.94) (−509.54, 219.55) | roof **49.38**, parapet 50.15 | storeys 10–12. Set back about 2.2 m from the cornice edge on Fifth Ave and the bar ends. On the court side it is flush with the shaft |
| `M_AtticW` + `M_ParapetW` | west wing, from the bar to the wing's N end; outer face 4.1 m behind the W cornice | roof **48.99**, parapet 49.68 | the bar attic's W end steps 1.5 m further west than the wing attic face |
| `M_AtticE` + `M_ParapetE` | east wing, ends 25.5 m up the wing at (−466.51, 249.0) / (−473.12, 245.97); outer face 4.1 m behind the cornice | roof **46.10**, parapet 46.80 | the bar attic's E end steps 2.0 m further east than the wing attic face |
| `M_Junction` | bar / east-wing junction, 3.5 m long | 48.70 | returns 48.2–49.15 |
| `M_Tower` | bar frame u −460.0..−452.1, v 263.8..272.0 (world (−483.05, 218.75)…(−475.97, 227.67)) | roof **56.26** | 5 m of it projects into the court. Modelled from the ground |
| `M_FlueW/E` | on the tower's S edge | **59.45** | two small flues (59.4–59.5) |
| `M_Court` | whole court between the wings, from the bar to the rear block | **15.93** | one-storey (+mezzanine) court block. The flat east half is visible |
| `M_Skylight` | 15.5 m wide (from the W wing court face) × 22 m along the W wing from the bar | eave **17.60**, flat ridge strip (2.4 m) **20.35** | hipped skylight over the court hall (pale ribbed glazing in imagery) |
| `M_CourtStrip` | 9.5 m strip east of the skylight, widening north of u 17 to the east wing | **20.44** | flat roof, with small units (21–21.6) on it |
| `M_RearLink` | between the skylight's N end and the rear block | **24.01** | |
| `M_Rear` + `M_ParapetRear` | between `R_NW` (on the OSM north line, about 1 m north of OSM) and the W wing N end / `R_SE` | roof **25.37**, parapet 25.70 | 4-storey rear block (Kevin's Deli). The garage deck is beyond it to the north |
| `M_NorthLow` | north of the east wing end, 4.2 m east of the cornice line, chamfered NW corner | **13.95** | one storey |
| `M_CornerAnnex` | Fifth / Dithridge corner, 4.9 m east of the cornice line, from 2 m behind the Fifth Ave wall to 18 m up Dithridge | **15.27** | one-storey projection (a dark flat roof in Google 3D) |
| `M_WestAnnex` | Fifth Ave end of the west alley, 9.5 m long, 4.5 m wide | **15.45** | mirrors the corner annex; owner unknown |
| `M_WestPassage` | west alley, 43 m long (y 211–263), 4.5 m wide | **12.75** | covered passage, 2.5–3 m above the alley floor (returns 12.6–12.9). Seen only as a dark strip from above; owner unknown |
| `M_Stack` | west wing's inner NE corner, 3 × 3 m | **50.18** | red-brown brick chimney, 1.2 m above the wing roof |

Materials (shared names and values): `MAT_BuffBrick` (0.80, 0.72, 0.56), `MAT_Limestone` (0.78, 0.74, 0.66),
`MAT_CopperRoof` (0.30, 0.55, 0.47) for the cornice, `MAT_RoofMembraneDark` (0.30, 0.28, 0.26), `MAT_SkylightGlass`
(0.35, 0.42, 0.46) and `MAT_BrickRed` (0.45, 0.20, 0.15) for the stack.

## Lidar check (`node scripts/hero.mjs verify webster_hall`)

| Metric | Value |
|---|---|
| `roof_residual_median_abs` | 0.03 |
| `roof_residual_p95_abs` | 0.366 |
| `cells_model_only_beyond_1m` | 0 |
| `iou_lidar_tolerant` | **0.934** (misses the 0.95 gate and the 0.97 target) |

The miss is all neighbours inside verify's 6 m band (`src/iou_cells.py` classifies the 286 lidar-only cells):

| Lidar-only cells | Count |
|---|---|
| Webster Hall Parking Garage (`way/103686985`, decks 18–23, abuts the north lot line) | 228 |
| Bellefield Towers (2–5 m west) | 48 |
| Isolated low returns (12.7–14.2: Dithridge steps / porch, 1 cell in the alley) | 5 |
| Cells without points | 5 |

With the two neighbours left out, the tolerant IoU is **≈ 0.997**. The export pass therefore needs
`--accept-iou "Webster Hall Parking Garage (228 cells) and Bellefield Towers (48 cells) lie inside verify's 6 m band; excluding them iou_lidar_tolerant ≈ 0.997"`.

The remaining worst roof cells are 2–3 m bumps on low roofs that are not modelled: rooftop units on the court block at
(−476, 230), 19.0, and on the strip at (−486, 236), 21.6.

## For the facade pass

- **Fifth Ave front (S, 5.47°), wall line 0.9 m inside `S_COR`:**
  - **Bays:** about 18–19 bays of single windows between brick piers. The piers run up the shaft, and each bay finishes in a round arch under the copper cornice.
  - **Base:** 2-storey rusticated limestone base (`MAT_Limestone`). The base storey is about 4.5 m; the shaft storeys average 3.26 m (cornice soffit about 39.0 − Fifth Ave 9.7 = 29.3 m for 9 storeys).
  - **Main entrance:** at the centre, a round-arched opening rising through both base storeys, with vertical mullions. The lidar shows its canopy / marquee at z ≈ 12 out to v ≈ 246, across bar-frame u −461..−455 (in front of the tower bay).
  - **Second canopy:** a dark flat canopy on the base east of the entrance.
- **Attic:** 3 storeys of 3.2 m (39.8 → 49.38) with paired windows and a light top cornice. The parapet top is 50.15.
- **N Dithridge St (E, 114.6°) and the west party wall (108.9°):** same order as the front: cornice and attic setback.
  - The east wing attic is lower (46.1, so probably 2 storeys plus a deep parapet, or a lower top floor).
  - Its north 15 m (y 249–264) has no attic.
  - The west wall faces the alley and Bellefield Towers and is mostly hidden: plain buff brick with simple windows.
- **Court faces:** buff brick with no cornice. The attic is flush with the shaft on the court side.
- **Signs:** the address / name lettering on the entrance (e.g. "WEBSTER HALL" on the canopy) must be checked on Street View. Use a `SIGN_` panel only if the wording is legible.
- **Lower pieces:**
  - The corner annex (Dithridge) and the west annex read as dark one-storey projections.
  - The north low block is the service end on Dithridge.
  - For all three, take the facade treatment from Street View.

## Uncertainties

- **Cornice projection** (0.9 m) and the shaft wall position: walls return no lidar points. The cornice crown band is
  1.5–2 m wide on the bar ends, and an occlusion gap behind the front cornice hides the ledge there.
- **West passage / west annex ownership:** they are low structures in the gap between Webster Hall and Bellefield Towers, outside both
  OSM outlines, and are modelled here so that the gap is not left empty. The review should check them on Street View from
  Fifth Ave / Bellefield Ave.
- **Rear block:** it is assigned to Webster Hall (beige brick with a row of windows, as seen from the NW in Google 3D). The
  garage deck north of it is not modelled.
- **Tower base:** the tower's court side is modelled down to the ground through the court block.

## Facades (pass 2)

Script: `src/facades.py` (re-runnable). It runs `massing.py` again, rebuilds every child collection except
`WEBSTER_HALL_MASSING`, adds box UVs, runs verify and saves. Each exposed vertical face of each massing prism is clipped
against the other prisms, sampling every 0.25 m. Grounded covers raise the bottom of the face, the cornice caps its top,
and thin canopies are ignored. The face then gets a skin 0.12 m proud of the massing, with openings recessed 0.10 m.
The massing stays the source for the shadow and the collider. Faces are grouped into `_FACADE_S` / `_E` / `_W` / `_N`
/ `_COURT` by their outward normal, or by a point 1.5 m outside the face that falls over the court block.

**Evidence** (Street View, reference only: nothing saved or traced):
- Dec 2024, Fifth Ave: from (40.44673, −79.95111) heading 5 and from (40.44674, −79.95099) heading 320.
- Apr 2024, Fifth Ave: from (40.44659, −79.95121), a frontal view. Used for the bay count.
- Dec 2024, Fifth/Dithridge corner: from (40.44677, −79.95063) heading 310.
- Nov 2024, N Dithridge St: from (40.44716, −79.95066) heading 240.
- Dec 2024, Fifth Ave west: from (40.44663, −79.95159) heading 40.

### Massing changes made in this pass (all in `massing.py`, each with a comment)

- **Rounded SE corner.** The acute (70.9°) Fifth/Dithridge corner is rounded over the full height in Street View, and
  OSM has a 4-point arc there.
  - Lidar: the apex of the cornice crown sits 2.0 m in from the sharp corner, which gives a cornice radius of 2.75. The
    wall is concentric with it (radius 2.15). The bar attic parapet gives a radius of 2.6.
  - The new `fillet()` helper rounds the `M_Shaft` ring, the merged cornice `M_CorniceSE` (outer and inner edges; it
    replaces `M_CorniceS` and `M_CorniceE`) and `M_AtticBar` / `M_ParapetBar`.
- **Cornice projection 0.6 m, not 0.9.** On N Dithridge St the brick face returns 300+ points at w = −0.6 from `E_COR`
  over z 16–36. The same projection is assumed on Fifth Ave and the west wall, where the wall is occluded.
- **Cornice soffit `Z_COR_BOT` 39.35, not 39.0**, so that it sits over the 9th-storey arcade.
- **`M_CornerAnnex` → `M_CanopyE`.** The "one-storey corner annex" is the long red marquee over the Dithridge entrances,
  which stands on slim posts. Its top is level with the base ledge. It is now a 0.42 m slab (14.85–15.27) with the same
  footprint as before.
- **New `M_CanopyS`, the Fifth Ave entrance marquee.**
  - **Superseded, see "Canopy depth, Dec 2026" at the end.** Lidar: the front edge is at bar frame v 247.1 (7.3 m out from the wall), top 12.56–12.71, across u −461.6..−455.8.
  - The strip between that edge and the wall has no returns at all, not even ground. The likely reason is a glazed
    roof, so the top is `MAT_SkylightGlass`. The red fascia reads WEBSTER / HALL.
  - **It causes the 16 `cells_model_only_beyond_1m`.** For the review: this is a lidar shadow, not a model error.
- **`M_WestAnnex` S end moved 0.2 m north** (`WA_S` −36.8), so that the new skin stays inside the lidar edge.
- **New materials:** `MAT_CanopyRed` (0.62, 0.08, 0.09) and `MAT_SoffitDark`.

### Elevations

- **Storeys:**
  - Ground floor: Fifth Ave sidewalk 9.85 up to the ledge at 14.85–15.25. Lidar: the Dithridge ledge top is at 15.2 and
    projects 1.2 m from the wall. It is modelled at 1.15 m on Dithridge and 0.45 m elsewhere.
  - 2nd floor: windows 16.25–17.95, in the rusticated stone.
  - Stone belt 18.7–19.2. Lidar shows a band at 18.5–19.2.
  - Floors 3–9: 2.88 m each. Windows 1.16 × 1.5. The 9th-floor windows are 37.05–38.35, under the arches.
  - Attic floors: 39.95, 42.95 and 45.95.
- **Street order (Fifth Ave, Dithridge, west wall):**
  - Base: 2-storey rusticated limestone (proud courses 0.44 m with 0.08 m joints).
  - Ground floor: tall windows 10.85–13.95 with eared stone surrounds. On Fifth Ave there are iron lanterns between them.
  - Brick piers (0.62 m) between the window stacks from 19.2 to 37.55, with corbel capitals.
  - A semicircular brick arcade over every 9th-floor window, outer crown 38.93.
  - Under the copper cornice: copper modillions every 0.8 m and a bed mould at 39.10–39.35.
- **Fifth Ave:** 18 stacks on a 3.2 m grid, anchored on the entrance axis at bar frame u −458.3 (the marquee centre).
  - Round-arched entrance, 4.1 m wide, crown 18.0, with a stone archivolt and keystone, five heavy white mullions in the
    fanlight, a bronze transom and doors.
  - A wide dark shop window across the two east stacks.
- **N Dithridge St:** the same order. Under the marquee there are two glazed doors in eared surrounds. The marquee
  fascia carries SIGN_2 `APARTMENTS`, SIGN_3 `WEBSTER\n^HALL` and SIGN_4 `OFFICES` (south to north; Street View shows
  "…MENTS", "WEBSTER HALL" and "OFFICES"). It stands on 5 slim posts.
- **Fifth Ave marquee:** SIGN_1 `WEBSTER\n^HALL` on the front fascia, and 2 posts.
- **Rounded corner:** the bands and the cornice wrap round it. SIGN_5 `WEBSTER HALL` is the carved lettering on the stone
  at about 16.5–16.9, on a 1.7 m tangent panel, in `MAT_Limestone`.
- **Attic:** on the street faces, two windows per bay (0.92 m wide), a terracotta band at the attic floor, a top cornice
  0.55–0.20 m under the roof, and a parapet coping. The court faces have one window per bay.
- **Court faces, wing ends, tower and rear block:** buff brick with a 3.2 m window grid on every storey that fits above
  the covering volume. The tower has two more rows (50.7 and 53.6). The rear block has 4 rows.
- **Low pieces:**
  - North block: one row of windows.
  - West annex: limestone, with a dark door on its Fifth Ave face. The Street View of it is a one-storey stone block with
    a door.
  - West passage: plain brick.
- **Roofs (`_ROOFS`, `_ROOF_DETAIL`):**
  - The two rooftop units found in the lidar: one on the court roof (−479.6..−474.6, 228.3..231.9, top 18.95) and one on
    the strip (−487.2..−484.7, 235.0..237.3, top 21.60).
  - Two low hatches on the bar roof.
  - Glazing bars every 1.2 m on the slopes of the court skylight.

### Result

| Metric | Value |
|---|---|
| Triangles | 40,826 (massing 652) |
| Mesh objects | 127 |
| Materials | 13 |
| `SHADOW` | 640 tris, ok |
| `COLLIDER` | 15,346 tris (budget 16k), ok |

Verify (`node scripts/hero.mjs verify webster_hall`):

| Metric | Value |
|---|---|
| `iou_lidar_tolerant` | 0.9358 (was 0.9339) |
| `roof_residual_median_abs` | 0.03 |
| `roof_residual_p95_abs` | 0.366 |
| `cells_lidar_only_beyond_1m` | 264 (was 286) |
| `cells_model_only_beyond_1m` | 16 (was 0; all of them are the Fifth Ave marquee strip, see above) |
| `iou_lidar` | 0.8566 |
| `iou_osm` | 0.8815 |

`src/iou_cells.py` breaks down the lidar-only cells:

| Lidar-only cells | Count |
|---|---|
| Webster Hall Parking Garage | 221 |
| Bellefield Towers | 41 |
| Flat, low | 2 |

With the two neighbours left out, the tolerant IoU is about 0.996. Suggested waiver for the export:
`--accept-iou "Webster Hall Parking Garage (221 cells) and Bellefield Towers (41 cells) lie inside verify's 6 m band; excluding them iou_lidar_tolerant ≈ 0.996; the 16 model-only cells are the glazed Fifth Ave marquee (lidar front edge at 7.3 m, no returns behind it)"`.

### Open points for the review

- **The rounded corner has no windows.** Street View shows a stack of windows on the curve. It is modelled as 8 flat
  segments of 0.5 m, too narrow for openings.
- **Fifth Ave marquee depth** (settled Dec 2026, see the last section): 7.3 m rests on the lidar front edge alone. If the review judges it shallower, shorten
  `_cv0` in `massing.py`, which also clears the model-only cells.
- **Assumed rather than measured:**
  - the base storey heights;
  - the 2.88 m shaft storeys;
  - the attic rows;
  - the Fifth Ave and west-wall cornice projection (0.6 m, measured on Dithridge only).
- **West wall:** the street order is assumed (it faces the alley and Bellefield Towers). The arcade was seen from the SW
  in Street View.
- **Rear block N face:** it has windows, but in reality it abuts the parking garage deck.

## Export pass

- **West annex:** the Dec 2024 Street View (review) shows that it is the maroon/brown brick entrance vestibule of the
  neighbour at **4401 Fifth Ave**, with glazed double doors up a short step flight. It is not Webster Hall's. It is
  kept in brown brick (`MAT_BrickRed`) so that the alley mouth is not left open.
- **Massing changes:**
  - `M_Junction` is at 48.97, out to 2.8 m up the wing (lidar flat at 48.75-49.25).
  - The skylight's south eave is square to the west wing (`SKY_S`), and `hip()` has a 4.4 m run at the south end and
    3.5 m at the north end.
  - `M_CourtStrip` is narrower (`STRIP_E` = `W_IN` - 23.3) and starts at `STRIP_S`.
  - New `M_CourtStep` at 18.98.
  - The `M_CanopyE` soffit is at 14.84.
  - `MAT_SoffitDark` has become `MAT_DarkBronze`.
- **Facade changes:** see "Fixes after review" in REVIEW.md.

## Follow-up: the west annex is not an entrance

- Bellefield Towers' hero (integrated later) models the brown-brick vestibule with the glazed double doors and step
  flight at the alley mouth: it is the single 4401 Fifth Ave entrance (lettered "Bellefield Towers" over the doors,
  Street View Dec 2024 from Fifth Ave west, pano at 40.446632, -79.951592, heading 22). The export pass had put a
  second glazed door with 3 steps on `M_WestAnnex`'s S face, 4.3 m east of it, which does not exist.
- East of the vestibule, Street View shows a plain buff-brick wall with a light coping, recessed behind the vestibule,
  with a low stone / brick pier in front of it (not modelled). The lidar agrees: the annex's roof returns (15.4-15.5)
  end 34.2-34.3 m south of the NW cornice corner (w 0.5-3.5 m) and the strip in front has no returns.
- Fix: `WA_S` along −36.8 → −34.4 (S face at y ≈ 214.5, 2.4 m back), the door / surround / steps on the S face are
  gone (`F_WestAnnex_S2` is now a plain skin, `F_WestAnnex_S2_d` only carries the coping belt), and the annex is buff
  brick (`MAT_BuffBrick`) instead of `MAT_BrickRed`. Verify: `iou_lidar_tolerant` 0.9329 (0.9339 before; same waiver),
  roof median 0.03. Pack: 987.5 kB, 12 primitives, 39,500 triangles.

## Canopy depth, Dec 2026

The Fifth Ave marquee was 7.3 m deep (slab 7.5 m) and stood 2.3 m (slab 2.4 m) past our kerb line, over the road. It is
now **4.0 m** deep (slab 4.2 m) from the massing wall: `_cv0` 247.1 → 250.4 in `massing.py`, and `facades.py` reads it from
there for the slab, the tie rods and `SIGN_1`.

- **The lidar edge was most likely a parked vehicle.** The 38 returns (one flight line) cover v 247.06–248.14,
  u −460.4..−455.6, z 12.56–12.73: 4.8 m long, 2.95–3.1 m above the street, outer side 2.3 m from the kerb line, which is
  where a van or box truck at the kerb would be. The class 2 ground returns beside them are carriageway: the cross-fall
  goes on falling to v 247.0 with no kerb step. Not proof: the roof tilts 9 % down toward the wall.
- **The real front edge is in the scan shadow.** From v 248.1 to the wall there are no returns of any class.
- **The kerb line holds.** East of the entrance (u −440..−425) the ground returns step up at v 248.5–249; streets.json
  and ground.json have 249.3–249.4 in front of the entrance.
- **Imagery** (satellite and Street View): cars park in front of the marquee; its front edge ends about 1 m behind the
  kerb; depth about 5 m, ± 0.5–1 m. The model has 5.05 m from wall to kerb, so 5 m of depth and 1 m of setback do not both
  fit; the setback was kept. The red box ends 0.98–1.09 m behind the kerb, the slab 0.8–1.0 m.
