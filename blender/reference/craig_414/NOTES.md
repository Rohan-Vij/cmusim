# S Craig St storefront, Rose Tea Cafe (`craig_414`, OSM way/324870282): massing notes

This is a one-storey retail block on the **west side of S Craig St**, between Fifth Ave and Forbes Ave. It is private,
**not CMU** (`cmu:false`). OSM has only `building=yes` and no name. Street View (Sep 2026) shows two shop bays:

- **414, Rose Tea Cafe** (south bay). The sign reads "ROSE TEA CAFE" with "Taiwanese Style Cuisine" below it.
- **412, A2 Tacos y Tequila** (north bay). It was vacant in Sep 2026: the windows are papered over, but the black "A2
  TACOS Y TEQUILA" sign is still up.

The suggested slug number is 414 because Rose Tea is the main tenant. 412 is in the same building.

Neighbours (ref.json, Google 3D, Street View):

- **North: way/324870284, Caliban Book Shop (hero `craig_410`).** Its roof is about 1 m lower (h 2.0-2.7). Its dark
  brick front pier sits at our v 10.15-10.6, and craig_410 places its S wall at **v 10.146**.
- **South: way/272917029, Subway (416), procedural.** It has the same one-storey roof, and that roof continues across
  the party line with no step, parapet or change in slope (median residual to our plane is 0.013 m). Further south
  is the brick mansard building with Chase bank (way/853372508).
- **West (rear):** an open car park, DEM 6.22-6.32, about 1.3 m above the S Craig sidewalk. A white dumpster enclosure
  or shed stands behind the NW corner (Google 3D). It is outside the outline and gives no lidar returns above 1.5 m,
  so it is not modelled.
- **East (front):** the S Craig St sidewalk. A big street tree stands in front of the A2 bay, and a cast-iron lamp post
  and the Rose Tea / Subway parklet (wooden planter fence, tables) are at the kerb.

Sources: the lidar (USGS 3DEP 2024 QL1, in ref.json), plus Google Maps 3D at headings 0, 45, 90, 135, 180, 225, 270
and 315 and top-down. Street View (Sep 2026) was taken from the "411 S Craig St" pano (heading 270, frontal), the pano
in front of 416 (heading 300) and the pano near 404-411 (heading 235). I found no architect, date or published
drawing. It is a plain mid-20th-century commercial one-storey with later storefronts.

## Frames

- Grid G has origin O = (-302.996, -26.889), which is the OSM SW node, and is rotated TH = 4.7 deg, the same as
  craig_410. u = dx cos + dy sin (+u = east, toward S Craig St); v = -dx sin + dy cos (+v = north, toward Caliban).
  craig_410's grid maps to ours by u = u' - 8.198, v = v' + 10.546.
- **The front (S Craig St) is the EAST face, at u = 21.20.** Heights are h = Z - 6.02 (Z = NAVD88 - 272).
- World corners:
  - SW (-302.27, -27.08)
  - SE (-281.85, -25.40)
  - NE (-282.69, -15.19)
  - NW notch: (-301.62, -16.74) and (-301.56, -17.49)
  - NW (-305.32, -17.80)
- Plan: **u W(v)..21.20, v -0.25..10.00**, where the rear line is W(v) = 0.65 - 0.24 v (0.71 at the S end, -1.57 at
  v 9.25). A **NW notch** (u < 2.20, v > 9.25) is cut out. Front width 10.25 m, depth 20.5-22.8 m.
- Ground: the S Craig sidewalk (DEM 0.4 m outside the front) is 4.87 at the S end and 4.94 for v 1..5, then 5.12 for
  v 7..9 and 5.22 just north of the N wall. The rear car park is 6.22-6.32. Model base Z 4.48 (lowest ring cell 4.78
  minus 0.3).

## Massing (src/massing.py, collection CRAIG_414_MASSING)

| Object | Extent (G) | Heights (Z) | Notes |
|---|---|---|---|
| `M_Main` | plan above | base 4.48, roof plane | Walls go straight to the roof. Roof plane h = 3.059 + 0.03103 u + 0.00393 v (lstsq over 2,507 returns, median abs res 0.033). It falls to the rear: Z **9.74** at the fascia foot (u 20.55), **9.07-9.10** at the rear wall. No parapet on the S (Subway) or W (rear) sides. |
| `M_Wedge` | u W..4.30, v -0.25..3.35 | top h = 3.85 - 0.163 (u - 0.3): Z **9.80-9.94** along the rear wall, meeting the plane at u 4.3 | In the SW rear corner the roof rises toward the rear wall instead (0.25 m strips: h 3.85 at u 0.3, falling to 3.15 at u 4.6). Its N side shows as a 0.44 m ridge (u 1.4-3.6, v 3.13-3.60). North of v 3.3 the rear is low again. Probably a raised rear section or a tapered cricket over a drain in the valley at u ~4.5. |
| `M_Fascia` | u 20.55..21.18, v -0.23..9.98 | top **10.42** (h 4.40) | The front sign band. The roof returns jump from 3.70 to 4.33-4.45 at u 20.55-20.60 and stay there to the front (4.44 at v 9-9.8). |
| `M_ParapetN` | u 2.22..20.54, v 9.55..9.98 | top = roof + 0.42 (Z 9.61 at the notch end, 10.17 at the fascia) | Low parapet on the Caliban party wall (clusters at v 9.24-9.75, 0.33-0.41 above the roof). |
| `M_RTU_1` | u 9.95..11.70, v 1.14..4.27 | top 10.94 (h 4.92) | Main rooftop unit, 83 returns, p50 4.84, p90 4.94 |
| `M_RTU_2` | u 12.70..14.08, v -0.23..1.10 | top 10.46 (h 4.44) | Sits on the S party line; the lidar cluster runs to v -0.18 |
| `M_RTU_3` | u 8.83..10.01, v 0.32..0.89 | top 10.55 (h 4.53) | Small unit |
| `M_Unit_4` | u 16.72..17.39, v 7.74..8.21 | top 10.64 (h 4.62) | Small unit or exhaust fan, N half |
| `M_Vent_1` | u 7.81..8.11, v -0.07..0.43 | top 10.46 | Flue / vent, 5 returns |
| `M_Vent_2` | u 4.35..4.58, v 6.32..6.61 | top 10.21 | Vent stub, 6 returns |
| `M_Vent_3` | u 13.08..13.37, v 1.99..2.17 | top 10.34 | Vent stub, 3 returns |

Triangles: **140** (shadow 140, collider 140). Placeholder materials, all shared names: `MAT_Brick` (walls),
`MAT_RoofMembraneDark`, `MAT_SidingGrey` (fascia) and `MAT_MetalGrey` (units).

## Elevations (for the facade pass)

The building is **one storey**. From the sidewalk (~4.95) the front rises to the roof at Z 9.74, about 4.8 m, and to
the fascia top at 10.42, about 5.4 m. The rear wall is only 2.7-3.6 m above the car park.

### East: the S Craig St front (u 21.20)

Bay positions come from a camera fit on the frontal 411 S Craig pano. The camera is at about u 31.3, v 7.1, Z 7.46
(2.5 m over the street). The fit uses f = 414 px, a vertical fov of 80 at 1536x695, and horizon y 405.7 at pitch 8.
It checks against the fascia top (10.42), against Caliban's S pier (fitted at v 10.03-10.47; craig_410 has it at
10.15-10.6) and against the ~0.9 m door widths. Bay edges are good to about +/-0.2 m.

From south (left, seen from the street) to north:

| v | What | Heights (Z) |
|---|---|---|
| -0.57..-0.02 | **Red brick pier** between Subway and Rose Tea. The party line v -0.25 splits it; model our half, or the whole pier if Subway stays procedural. | to the fascia top 10.42 |
| -0.02..4.68 | **414, Rose Tea Cafe.** Full-height storefront glass in a dark aluminium frame on a low kick plate (~0.45 m). A big menu board stands in the south window. The **entrance door is at the north end of the bay, v ~3.4..4.2**, glass in a dark frame, with "414" on the transom. Above the glass is a pale-green / yellow transom-sign band, then the grey siding with the ROSE TEA CAFE sign. | kick to ~5.4, glass ~5.4-8.2, transom band 8.2-8.8, siding 8.8-10.42 |
| 4.68..5.16 | **Red brick pier** | to 10.42 |
| 5.16..~9.9 | **412, A2 Tacos y Tequila (vacant).** Storefront glass papered over behind a dark frame, with a dark transom band above. The **door is near the north end, v ~8.2..9.05**, glass in a dark frame with a small number plate ("412") above. North of the door is a narrow light panel or sidelight up to the N end. The black A2 sign is on the siding. | glass ~5.3-8.0, dark transom 8.0-8.8, siding 8.8-10.42 |
| ~9.9..10.0 | N end: a thin jamb or pier against Caliban's dark brick S pier | to 10.42 |

- **Sign band (`M_Fascia`).** Grey / white **horizontal clapboard siding**, about 1.6 m tall (Z 8.8-10.42), with a
  light cap. It runs across all of 412-416, Subway included. In the obliques and the 235 pano it reads as slightly
  sloped (a shallow mansard face): the lidar top is flat 0.65 m deep, but the returns at the very front edge sit
  0.1-0.3 m lower. Check this in Street View before you decide between a vertical face and one leaning back at
  ~10-15 deg. The brick piers rise through it to the top.
- **Signs, all legible in Street View:**
  - `SIGN_1` on the siding over 414: "ROSE TEA CAFE\n^Taiwanese Style Cuisine". Red-orange and blue letters with a tea
    cup logo; the second line is dark on a white strip.
  - `SIGN_2`, a black panel over 412: "A2\n^TACOS Y TEQUILA". Gold / cream letters.
- Sidewalk props (lamp post at about u 22, v 2.5; the street tree in front of the A2 bay; the parklet fence, planters
  and tables in front of 414 / 416; the A-frame sign) are not part of the building.

### Other faces

- **North (v 10.00).** Party wall with Caliban. Only the strip above Caliban's roof shows, about 1.0-1.4 m of plain
  brick or block plus the low parapet. The notch faces (u 2.20 and v 9.25) look onto a small gap behind Caliban's rear;
  paint them plain.
- **South (v -0.25).** Party wall with Subway, hidden: the roofs are continuous. Do not add a parapet here.
- **West (rear, along W(v)).** Faces the car park and is 2.7 m tall above it (3.6 m at the SW wedge). Google 3D shows
  a dark painted block or brick wall. No openings could be made out; a rear service door is likely but not confirmed.
- **Roof.** Dark membrane. The units are grouped in the south half over Rose Tea: one big unit plus several small
  boxes and vents, some with white-sealed curbs in the top-down. The A2 half is mostly clear. No skylights could be
  seen.

### Entrances (from the S Craig sidewalk, at grade, no steps)

| Door | v (at u 21.2) | World (x, y), centre | Sill Z |
|---|---|---|---|
| Rose Tea Cafe, 414 (main) | 3.4..4.2 | (-282.18, -21.36) | ~4.96 |
| A2 Tacos y Tequila, 412 (vacant) | 8.2..9.05 | (-282.58, -16.53) | ~5.14 |

Sills: the sidewalk DEM at the door plus 0.02. The sidewalk rises ~0.2 m from the 414 door to the 412 door.

## Lidar check (hero/verify.json)

| Metric | Value | Target |
|---|---|---|
| `roof_residual_median_abs` | **0.045** | <= 0.15, met |
| `roof_residual_p95_abs` | **0.408** | <= 1.0, met |
| `cells_model_only_beyond_1m` | **0** | 0, met |
| `iou_lidar_tolerant` | **0.4624** | >= 0.97, missed: waiver needed |
| `iou_lidar` / `iou_osm` | 0.3589 / 0.8602 | |
| `cells_lidar_only_beyond_1m` | 322 | |

`src/audit.py` writes `src/_audit.json`; re-run it after any change. It shows that **no lidar-only cell is inside our
outline.** The 322 break down as:

- 137 on Caliban / way/324870284 (125 inside, 12 within 1 m).
- 73 on Subway / way/272917029 (65 inside, 8 within 1 m). Its roof is continuous with ours.
- 112 on open ground:
  - 67 are the S Craig street trees and lamp poles east of the front (u > 21.2);
  - 36 are the rear trees and poles west of the rear wall;
  - 9 are the big tree south of the SW corner (v < -0.25).

The largest roof residuals (+0.3..+0.76 m) are DSM max-surface cells that clip the edges of the units, the N parapet
and the fascia.

Suggested waiver text: "lidar-only cells are the N and S party-wall neighbours (Caliban way/324870284, Subway
way/272917029, whose roof continues ours with no break) and S Craig / rear street trees; none is inside the outline
and there are 0 model-only cells (src/_audit.json)".

## Integration notes

- The OSM Subway outline (way/272917029) has its N line slanting from (20.59, -0.24) to (3.95, 0.85). Our S wall at
  v -0.25 therefore overlaps the procedural Subway building in a thin triangle that is up to 1.1 m wide at the rear
  (u 4) and 0 at the front. Both roofs are at about the same height, so z-fighting is possible there. Not hidden here,
  because Subway is a different building. The integrator should check this from above.
- There is a 0.15 m slot between our N wall (v 10.00) and craig_410's S wall (v 10.146). It is hidden at the front by
  Caliban's S pier and its 1.2 m return, but check from the street at an angle.

## Uncertainties

- **The S party line.** The lidar cannot see it. It comes from the Street View fit of the Subway / Rose Tea pier
  (v -0.57..-0.02) and OSM's SE node. OSM's rear jog to v 0.85 is ignored.
- **The NW notch** rests on missing returns only (u -1.6..2.2, v 9.3..10.0). It could instead be a lower roof under
  1.5 m above the rear ground. It is invisible from the street.
- **The wedge** (SW rear corner, rising to the rear) is clear in the lidar, but nothing in the imagery explains it.
- The siding band's slope and depth (see above).
- The bay and door positions are good to about +/-0.2 m (single frontal pano; the tree hides the A2 bay's upper half).
- The rear wall was not seen from the ground.

## Facades (src/facades.py)

`src/facades.py` can be re-run. It re-execs `massing.py`, makes three massing edits (below), rebuilds every other child
collection of `CRAIG_414`, adds box UVs, runs the lidar check and saves.

- **Triangles: 764.** Shadow 140, collider 520.
- **13 materials:** `MAT_Brick`, `MAT_PaintedMasonry`, `MAT_SidingGrey`, `MAT_GlassDark`, `MAT_GlassLitGreen`,
  `MAT_MullionDark`, `MAT_MetalCoping`, `MAT_MetalGrey`, `MAT_SignDark`, `MAT_SignWhite`, `MAT_PaperKraft`,
  `MAT_Plywood` and `MAT_RoofMembraneDark`.

### Evidence
All views are Street View, Sep 2026, from the east kerb of S Craig St:
- **411 S Craig pano**, frontal, heading 262, pitch 0, fov 50. With pitch 0 the facade maps linearly, so heights come
  from two references at the middle pier: the sidewalk (4.97) and the band top (10.42), giving 63.5 px/m.
- **416 S Craig pano**, heading 305:
  - the piers' stepped sides;
  - the storefront recess under the band;
  - the ROSE TEA / CAFE lettering with its tea-cup logo.
- **Pano north of 411**, heading 230: the 412 sign, mostly visible past the trunk.

Positions along the front: each bay's ends come from the massing camera fit, and features inside a bay are placed by
their pixel fraction within it.

### Corrections to the massing notes
- **The 412 tenant is "1942 Tacos y Tequila", not "A2".** The frontal pano clearly shows a large "1942" with a gold
  flourish beneath it on the black banner, and "TACOS Y / TEQUILA" to its right. In the 230 pano the trunk hides the
  "19", so it reads "42 TACOS Y TEQUILA". The bay was vacant in Sep 2026: papered windows, plywood in the sidelight,
  but the sign still up.
- **The north end is a full red brick pier at v 9.50..10.00,** as wide as the middle pier. It is not a thin jamb. The
  412 bay is therefore v 5.16..9.50, and its door is at **v 7.88..8.64**, not 8.2..9.05.
- **The storefronts are recessed and the siding band overhangs them.** `M_Main` is rebuilt with its front wall at
  **u 20.90**, the storefront plane. `M_Fascia` is rebuilt down to the band's real bottom edge at **Z 8.75**, so it
  overhangs the storefronts by 0.28 m and its soffit shows. The roof footprint and heights are unchanged (the band
  still ends at u 21.18), and the verify metrics are identical.
- **The siding band is vertical, not a sloped mansard face.** Its top edge reads straight and level in the frontal pano
  at pitch 0. The low front-edge returns are the cap and the pier tops.
- The massing walls are repainted `MAT_PaintedMasonry`: the dark painted block of the rear, the party walls, the notch,
  the wedge and the parapet. `MAT_Brick` is now only the red front piers.

### East: the S Craig St front (`CRAIG_414_FACADE_E`), south to north
The storefront glass plane is u 20.92. Pier faces are at u 21.30 below the band and 21.24 within it; the band face is
at 21.18.

| v | What | Heights (Z) |
|---|---|---|
| -0.25..-0.02 | **Red brick pier**, our half of the Subway / Rose Tea pier. Stepped: 0.40 m proud up to the band bottom, then narrower and 0.34 m proud through the band. | to 10.42 |
| -0.02..4.68 | **414 Rose Tea Cafe:**<br>- dark kick base;<br>- two shop windows in dark bronze frames, mullion at v 1.69, with a white menu-board panel in the south window;<br>- glass door v 3.38..4.28, dark frame and pull, leaf to 7.40, transom 7.40..7.65 carrying "414";<br>- glass sidelight v 4.32..4.66;<br>- dark header;<br>- lit pale-green clerestory (`MAT_GlassLitGreen`: glass over the green interior wall). | kick to 5.41, glass 5.41-7.65, header 7.65-7.93, clerestory 7.93-8.70, trim to the band at 8.75 |
| 4.68..5.16 | **Red brick pier**, stepped as above | to 10.42 |
| 5.16..9.50 | **412, vacant (1942 Tacos y Tequila):**<br>- one big pane, v 5.16..7.83, with three kraft-paper sheets;<br>- glass door v 7.88..8.64, full height to the header, with "412" on the glass and paper below it;<br>- sidelight v 8.69..9.50, boarded with plywood;<br>- dark header;<br>- dark transom glass. | kick to 5.32, glass 5.32-7.62, header 7.62-7.90, transom 7.90-8.70 |
| 9.50..10.00 | **Red brick pier**, stepped, with a small black box (a lamp or camera housing) at Z 6.35-6.62 | to 10.42 |
| whole front | **Siding band:** light grey horizontal lap siding (0.17 m exposure lines), a dark trim line along its bottom edge, and a light metal cap 10.42-10.48 over the band and the piers | 8.75-10.48 |

### Signs (`CRAIG_414_SIGN_DETAIL`)
Suggested styles are for the integrator, who owns `data/signs.json`; it is not edited here.

| Sign | Text | Where | What it looks like | Suggested style |
|---|---|---|---|---|
| `SIGN_1` | "ROSE TEA\nCAFE" | over 414 on the siding, v 0.95..3.70, Z 9.25..10.12 | red-orange "ROSE" / "CAFE" and blue "TEA" letters, outlined, applied straight onto the siding; a tea-cup logo to the left (not modelled) | `sans-bold`, colour ~#d8452f, background `none`, effect `raised` |
| `SIGN_2` | "Taiwanese Style Cuisine" | v 1.27..3.29, Z 8.95..9.20 | red-brown serif letters on a white oval strip | `serif`, colour ~#8a2a22, background `#f2f2f0` |
| `SIGN_3` | "1942\n^TACOS Y TEQUILA" | over 412, v 6.12..8.46, Z 9.21..10.23 | black wavy banner: big cream / gold "1942", gold flourish, "TACOS Y / TEQUILA" | `serif`, colour ~#e6d6a0, background `#0e0e10` |
| `SIGN_4` | "414" | the transom over the Rose Tea door | white numerals | |
| `SIGN_5` | "412" | top of the 412 door glass | white numerals | |

### Other faces
- **North:** party wall with Caliban. The strip above Caliban's roof and the notch faces are plain painted block (the
  massing faces).
- **South:** party wall. Subway's roof continues ours, and its procedural building hides the wall. No parapet.
- **West (rear, car park):** dark painted block with no openings seen. It gets **no proud skin**, for the same reason as
  craig_410's rear: a skin pushes real-roof edge cells into the model-only count. There is a metal roof-edge flashing
  along the top, following the roof and the SW wedge.

### Roofs (`CRAIG_414_ROOFS`, `CRAIG_414_TRIM_DETAIL`)
- Light metal coping on the N parapet, in 4 segments that follow the roof's fall.
- RTU louvres on the N faces and fan grilles on the three RTUs. Rain caps on the three vents.
- I could not see any membrane seams or skylights with confidence, so none are modelled.

### Entrances (both from the S Craig St sidewalk, at grade, no steps)
| Door | v | World (x, y), centre at the glass | Sill Z | Doors |
|---|---|---|---|---|
| 414 Rose Tea Cafe (main) | 3.38..4.28 | (-282.48, -21.36) | **4.96** | single glass leaf in a dark bronze frame, transom "414", 0.38 m recess behind the pier faces |
| 412, vacant (1942 Tacos y Tequila) | 7.88..8.64 | (-282.84, -16.94) | **5.05** | single glass leaf in a dark frame, papered, "412" on the glass |

Each sill is the highest sidewalk DEM cell 0.8 m out from the pier faces across the doorway, plus 0.02, with a dark
threshold. The sidewalk there runs from 4.94 (v 1..5) to 5.07 (v 9.9).

### Landscape hand-off (outside the building, not modelled)
- **Mulch strip in front of the 412 window,** v 5.2..7.8, u 21.3..21.7: a low bed edged with grey stone blocks.
- **Rose Tea / Subway parklet:** a wooden planter fence, tables, umbrellas and flower planters at the kerb, v about
  -6..2, in front of 414 and 416.
- **Cast-iron lamp post** at about u 22, v 2.5 (in front of the S pier, seen from the SE).
- **Big street tree** in front of the 412 bay, about u 23.5, v 7.5. It is already in the lidar canopy.
- **Hanging flower baskets** on the lamp post, and the Rose Tea A-frame sign.

### Street-level renders (blender/reference/craig_414/renders, EEVEE, eye 1.6 m above the street)
- `front.png` is taken from the 411 pano spot (u 31.3, v 7.1). The bay proportions, the stepped piers, the green
  clerestory, the papered 412 and the band height match the frontal pano.
- `se.png` is taken from the 416 pano, looking NW. The recess under the band, the pier steps and the 1942 banner match.
- `ne.png` is taken from the pano north of 411, looking SW. The N pier and the band end match. The 0.15 m Caliban slot
  needs checking in the app (Caliban is not in this .blend).
- `aerial.png` shows the roof: the units, the wedge, the parapet and the band.

### Lidar check after the facades (hero/verify.json)
- `roof_residual_median_abs`: **0.045**, unchanged.
- `roof_residual_p95_abs`: **0.408**, unchanged.
- `cells_model_only_beyond_1m`: **0**.
- `iou_lidar_tolerant`: **0.4624**, unchanged. It still needs the export pass's `--accept-iou` waiver with the text
  above.
- `iou_lidar` 0.3606 (was 0.3589); `iou_osm` 0.8565.

### Uncertainties
- The 412 door and sidelight positions come from one frontal pano, good to about ±0.15 m. The tree hides the band
  over 412 in the obliques.
- The small black box on the N pier could be a light or a camera.
- **Not modelled: the Rose Tea tea-cup logo** to the left of SIGN_1. It is a drawn mark, not lettering.
- The rear wall was not seen from the ground. No rear door was invented.
