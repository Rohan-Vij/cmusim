# ANSYS Hall (`ansys_hall`, OSM way/1001941217): massing notes for the facade pass

## Building

- ANSYS Hall, College of Engineering maker building (high-bay maker space, Ansys simulation lab, student
  collaboration space, classrooms, Ansys office suite). Address in OSM: 531 Hamerschlag Drive (CMU: 431 Hamerschlag Dr).
- Architect **Bohlin Cywinski Jackson** (Pittsburgh). Topped out 19 Nov 2018, opened 2019. **Four storeys, ~36,000 sf**,
  LEED Gold.
- Site: the former parking lot / loading dock **between Hamerschlag (north), Porter (south and east) and Scaife
  (west)**. CMU calls the result an "Engineering Quad". It connects to Hamerschlag's Graduate Maker Wing, to Porter, and
  to the Mall at plaza level.
- Design intent (BCJ, Metropolis): the massing, rhythm and **brick detailing take cues from Hornbostel's buildings**
  (patterns of void and solid, relief and niche, projecting brick). **Upper-level lounges have plain glass walls**. A
  **west-facing glass prow is screened with terra-cotta baguettes** for sun shading. Inside, a **glazed bridge crosses
  the high bay**. An **outdoor Maker Court** opens off the first-floor high bay. An **east-west campus walkway** starts at
  the site and is elevated over the engineering path. It passes under a Hornbostel arch with inches to spare.
- Neighbour heroes already modelled: **Porter Hall** (link strip south of v' -371.1, pyramid pavilion east of u' 7.45
  south of v' -355.3, the terrace base east of u' 8.7) and **Hamerschlag Hall** (arcade band and terrace 15.72 north of
  v -329.8). Scott Hall is further north across Hamerschlag Dr.

## Frame

Grid frame G, **TH = -15.5 deg**, the same frame as the Hamerschlag Hall lane:
`x = u cos TH - v sin TH, y = u sin TH + v cos TH`, `u = x cos TH + y sin TH, v = -x sin TH + y cos TH`.
u runs ESE (Scaife side -> Porter pavilion), v runs NNE (Porter -> Hamerschlag). Porter's lane uses TH -15.0, so its
(u, v) maps to ours as `u' = u - 0.00873 v`, `v' = v + 0.00873 u`. Z = NAVD88 - 272.

Grade (DEM, interpolated under the building): the west court and the area under the deck are flat at **7.9-8.0**. Along
the block the grade rises to the east: 8.0 at u -14, 9.0-9.5 at u -4, 10.1 at u 0 and 11.1 at u 6 (v -360..-370).
Footings go to **6.74** (lowest grade - 1 m).

The OSM outline is a poor fit (iou_osm 0.58). It lies ~5-7 m east of the real west wall, cuts the deck in half and runs
~3 m into Porter's link strip. The massing follows the lidar.

## Massing objects (ANSYS_HALL_MASSING, src/massing.py), all lidar-fitted

| Object | Plan (G frame) | z | Notes |
|---|---|---|---|
| M_Main | ring: NW (-15.25, -343.8), west wall u -15.25 to v -359.5, prow u -16.65 for v -359.5..-369.0, south edge v -369.0 to u -13.0, then u -13.0..1.5 to v -370.9, u 1.5..6.0 at v -368.4, east wall u 6.0 (v < -357.5) / u 7.3 (v > -357.5), north wall v -343.8 | 6.74 -> 26.62 | the four-storey block. Roof zmed 26.58-26.66 everywhere |
| M_ParapetE / S / S2 | u 5.3..6.0, v -368.4..-357.5 / u 0.5..6.0, v -368.4..-367.9 / u 0.5..1.5, v -370.9..-368.4 | 26.42 -> 27.2 | curb (27.0-27.3) along the edges next to the Porter light gap |
| M_RoofUnitA | u -3.0..0.6, v -368.3..-364.3 | -> 27.9 | air handler |
| M_RoofUnitB + M_FanB1 / B2 | u -4.6..-1.0, v -362.8..-360.3; fans at (-3.75, -361.4) / (-1.75, -361.5), r 0.55 | -> 27.9; fans -> 30.0 / 29.7 | twin-fan unit (exhaust stacks) |
| M_RoofBox1 / 2 | u -6.2..-4.8, v -362.3..-360.8 / u -6.2..-2.8, v -366.8..-365.3 | -> 28.6 | small rooftop boxes |
| M_DeckS | u -14.5..6.5, v -343.6..-337.8 | 6.74 -> 14.75 | the high bay under the Mall-level deck (deck 14.6-14.8) |
| M_DeckRimW / E / N | frame u -13.1..-0.4, v -343.6..-337.8, 0.8 m wide | 14.55 -> 15.85 | raised planter box on the deck (15.6-15.9; plants in the top-down imagery) |
| M_DeckM | u -14.5..0.3, v -337.8 -> the walkway slot (south edge (-14.5, -336.4) -> (0.3, -334.4)) | -> 15.0 | deck strip at 15.0 |
| M_DeckN | u -14.5..0.3, v -333.8..-329.85 | -> 15.0 | north deck at Mall level, meets Hamerschlag's 15.72 terrace at v -329.8 (0.7 m step) |
| M_Walk | the slot u -14.5..0.3 between the decks (2.6 m wide at the west end, 0.6 m at u 0.3) plus the east landing u 0.3..6.5, v -337.2..-331.0 | -> 11.5 | the open east-west walkway (11.39-11.55, rail tops 12.6) |
| M_Ramp | u -18.5..-14.5, v -337.0..-333.0 | 9.4 -> 11.4 (wedge) | walkway ramp / stairs down to the west court (grade 8.0) |

Key world points: main block NW corner (-106.57, -327.22), west step (-110.77, -342.35), prow SW corner
(-114.66, -351.13), SE corner at the Porter gap (-92.67, -356.6), east step (-88.5, -346.45), NE corner
(-84.84, -333.25); deck NW (-102.12, -313.98), deck NE (-87.86, -317.93); walkway east end (-82.99, -323.59), ramp foot
(-107.35, -317.87); fan stack (-100.19, -347.25); roof centre (-99.26, -342.95).

### Plan in one paragraph

A 4-storey flat-roofed block (22.5 m E-W x 27 m N-S, roof 26.62, ~18.6 m above the west court) fills the corner
between Porter's link strip (south) and pavilion (east). North of it a one-storey high bay (deck 14.75, ~6.8 m above
grade) runs to the Hamerschlag arcade. Its roof is the Mall-level deck (15.0) with a raised rim (15.85). An open
walkway at 11.5 cuts east-west through the deck. It comes up a ramp from the west court and lands on a wider platform
at the east end, between the deck and the gap to Porter's terrace.

## Elevations and floors (for the facade pass; from lidar + published descriptions)

- **Floors.** 4 storeys from the court (8.0) to the roof (26.62): ~4.65 m average. A plausible split is ground / high
  bay floor 8.0, 2nd floor ~12.7 (close to the 11.5 walkway, which the 2nd floor probably meets), 3rd ~17.0,
  4th ~21.5, with a ~0.8 m parapet/coping zone below 26.62. The **Mall-level deck at 15.0** is 3rd-floor-ish.
  Confirm in Street View: count the window rows on the west face.
- **West (prow) face, u -15.25 / -16.65**: faces the west court and Scaife. Its south 9.5 m (v -369..-359.5) steps out
  1.4 m. This is probably the **"west-facing glass prow" with terra-cotta baguette sunshades** (vertical terra-cotta
  fins over full-height glazing). The north part (v -359.5..-343.8) is likely brick with punched openings.
- **North face, v -343.8**: rises from the deck (14.75) to the roof (26.62), ~11.9 m, about 2.5 storeys above the deck.
  The lidar has returns at 23.4-25.5 just north of the wall (v -343..-344, u -9..5): a **canopy, sunshade or fin
  line at ~24-25** along the top of the north face. The upper-level lounges with plain glass walls are probably here,
  looking onto the Mall deck and Hamerschlag.
- **East face**: mostly hidden. u 7.3 is 1.2 m from Porter's terrace-level structures north of the pavilion. South of
  v -357.5 the wall (u 6.0) stands 1-1.5 m from Porter's pavilion. The gap is open to the ground (DSM 14-23 smear).
- **South face**: against Porter's link strip (v -370.9). East of u 1.5 there is a ~2.5 m light gap at v -368.4..-371,
  open to grade (no returns).
- **High bay (under M_DeckS)**: its west face u -14.5 faces the west court (grade 8.0). The high bay is ~6.8 m clear.
  Expect large glazing / overhead doors onto the **Maker Court** (likely the west court, u -25..-14.5, v -350..-330,
  grade 7.9-8.0, open in the lidar). The east face u 6.5 looks into the 1-2 m gap to Porter (open to grade 8-10).
- **Walkway (M_Walk, 11.5)**: open to the sky in the slot between M_DeckM and M_DeckN. Its rail tops are 12.6. Whether
  the deck parts over it are bridges (walkway passes under) or the slot is the only opening is not resolved. The DSM
  shows 15.0 directly over parts of the walkway band at u -3..0. Expect glass or metal guardrails along the slot edges
  and on the 15.0 deck edges. The walkway's east end (u 6.5) is 1.5 m from Porter's terrace wall. Here it probably
  turns or bridges toward the Hornbostel arch in Porter's / Hamerschlag's base.
- **Open stair well** u 0.3..6.5, v -331..-329.85: DSM drops to grade (8-10). This is probably a stair from the Mall
  level down to the walkway / court. It is not modelled.
- **Roof**: flat membrane at 26.62 with a 27.2 curb on the east and south edges by the Porter gap, a 27.9 air handler,
  a twin-fan unit with two stacks to 29.7-30.0, and two small 28.6 boxes. There is no continuous parapet in the lidar on
  the west and north edges, so use a thin coping.

Materials in the massing: `MAT_BuffBrick` (0.78, 0.68, 0.53), the same name as Posner's buff brick, so check the
colour against Hornbostel's neighbours; `MAT_RoofMembrane`; `MAT_MetalPanel` (curbs, rooftop units, deck rim);
`MAT_Paving` (deck and walkway tops). Window glazing must use a `*Glass*` name. The terra-cotta baguettes should be a
new `MAT_TerraCotta`.

## Imagery survey (Google Maps 3D, render lock held, tab closed; nothing saved)

Top-down view plus obliques from the west (heading 90) and the north (heading 195, over Hamerschlag's tower). Google 3D
mesh is soft, so treat this as guidance for the facade pass and confirm in Street View.

- **Roof (top-down)**: a pale flat membrane. A fenced equipment enclosure (dark fence lines) on the south-centre holds
  three round fans / units, and there are a few small vents. This matches M_RoofUnitA/B and the fans. Porter's pyramid
  pavilion is directly SE. East of the block, north of the pavilion, is Porter's dark X-braced skylight roof
  (Porter terrace, not ANSYS).
- **The deck rim is a planter.** The 15.85 frame around the deck centre is a raised planter box with plants (green in
  the top-down). The north deck (M_DeckN) is **paved in light/tan stripes** (bands across the deck, readable from the
  north). A small triangular planter with two vent caps sits at the Hamerschlag edge (Hamerschlag lane's side).
- **West face (seen from the west court)**: light **buff/tan masonry**, flat and plain, with a thin light coping.
  There are three parts across the face:
  - North (left from the court): a buff block with **two tall narrow vertical window slots** spanning about 2 storeys,
    over a **dark glazed base** (the high bay / ground floor), with a dark glazed band at the top floor.
  - Centre: a recessed **curtain-wall bay of 4 stacked horizontal glass bands** (dark grey mullions, one band per
    floor). This is probably the "glass prow" (its terra-cotta baguettes are not legible in the mesh).
  - South (right): buff masonry with **one tall narrow slot** near its south edge. The **"ANSYS HALL" lettering**
    (raised letters, 2 lines) is on this block next to the curtain wall, at about 2nd-floor height.
  Four floors read on this face, matching the published 4 storeys.
- **West court**: a stepped / terraced plaza of light paving bands with planters and small trees falls from the
  walkway ramp toward the court. This is landscape work (the Maker Court).
- **North face (from the north, over the deck)**: the upper storeys above the deck are light grey with dense
  **vertical fins/stripes** over glazing (the lounges' glass walls with terra-cotta/metal baguettes?). The bottom of
  the face at deck level is a darker glazed band. The rooftop units show above the parapet line.

## Lidar fit (hero.py verify, hero/verify.json)

| metric | value | target |
|---|---|---|
| roof_residual_median_abs | **0.03 m** | <= 0.15 OK |
| roof_residual_p95_abs | **0.21 m** | <= 1.0 OK |
| roof_bias_median | -0.02 m | |
| cells_model_only_beyond_1m | **0** | 0 OK |
| iou_lidar_tolerant | **0.576** | >= 0.97 (gate 0.95) **missed, explained** |

`src/iou_dump.py` (Blender, no save) and `src/iou_cells.py` (pipeline uv) attribute all **713 lidar-only cells**. The
verify mask takes structure within 6 m of the OSM outline, which here reaches deep into two modelled neighbours:

| cause | cells |
|---|---|
| Hamerschlag Hall arcade band / Mall plaza, v > -329.8 (Hamerschlag hero) | 192 |
| Porter Hall terrace base north of the pavilion, u' > 8 (Porter hero) | 186 |
| Porter Hall north link strip, v' < -371.1 (Porter hero) | 174 |
| Porter Hall pyramid pavilion (Porter hero) | 154 |
| other OSM neighbour outlines | 6 |
| unexplained (u 6.4, v -369.2: edge cell in the Porter light gap, 4.3 m above grade) | 1 |

**With the neighbour cells removed the tolerant IoU is 0.999.** The export pass needs
`--accept-iou "lidar-only cells are the modelled neighbours inside the 6 m buffer of the oversized OSM outline: Hamerschlag arcade band/Mall plaza (192), Porter terrace base (186), link strip (174) and pavilion (154); ANSYS-only tolerant IoU 0.999 (src/iou_cells.py)"`.

Stats (`hero.mjs stats`): 18 massing objects, **296 triangles** (shadow proxy 296, collider 296), all budgets ok.

## Boundaries with the neighbour heroes (do not move)

- **Porter link strip.** The ANSYS roof (26.6) continues south of v -370.9 in u -13..-9 to v -377, with a 27.4 rim
  at u -13. It is not modelled because the Porter lane owns v' < -371.1 (its `M_LinkN_A`, 28.0). That lane noted the
  boundary as uncertain. If the imagery shows the strip u -13..-9, v -371..-377 is ANSYS, it is a Porter fix, not an
  ANSYS one.
- **Hamerschlag**: the 15.72 band terrace starts at v -329.8. The ANSYS north deck stops at -329.85.
- **Porter pavilion / terrace**: ANSYS stays at u <= 7.3 (pavilion eave u' 7.45, terrace u' 8.7).

## Uncertainties

- Exact masonry colour (buff/tan in the mesh; brick vs. cast stone not resolvable), window module, floor levels
  (estimated above), and whether the vertical fins on the north face are terra-cotta baguettes or metal.
- The deck rim (15.85) is a planter in the imagery. Whether it also skylights the high bay is unknown.
- Whether the walkway slot is fully open, and how the walkway's east end connects (bridge to Porter's terrace at 16?
  stairs?).
- The 24-25 returns along the north face (canopy vs. sunshade fins).
- The open well u 0.3..6.5, v -331..-329.85 (stair down from the Mall).

## Sources

- Bohlin Cywinski Jackson, "Carnegie Mellon University, ANSYS Hall":
  https://www.bcj.com/projects/carnegie-mellon-university-ansys-hall-and-undergraduate-maker-center
- Metropolis, "ANSYS Hall Weaves Advanced Technology into a Historic Campus":
  https://metropolismag.com/projects/carnegie-mellon-ansys-hall-bcj/ (west glass prow with terra-cotta baguettes;
  glass lounges; glazed bridge over the high bay; walkway under a Hornbostel arch)
- CMU Facilities, Ansys Hall: https://www.cmu.edu/cdfd/buildings/ansys/index.html (4 storeys, 36,000 sf, Maker Courtyard
  off the first-floor high bay; links to Hamerschlag's Graduate Maker Wing and Scott Hall)
- CMU News, "Topping off ANSYS Hall" (Nov 2018): https://www.cmu.edu/news/stories/archives/2018/november/topping-off-ansys-hall.html
- Architect magazine project page: https://www.architectmagazine.com/?p=272421
- Lidar: USGS 3DEP PA_17County_D24 (2024).

Working files: raster_all.png / raster_z.png (world frame), raster_g.png, raster_roof.png, raster_deck.png and
raster_walls.png (G frame, OSM outline white, neighbours green), dsm.png, dem.png, dsm_hag.png, secg_all.png
(sections u -14/-8/-2/3, v -335/-345/-355/-365). Scripts: src/lidar_probe.py, src/dsm_g.py, src/massing.py,
src/iou_dump.py, src/iou_cells.py.

## Facades (pass 2, `src/facades.py`)

`src/facades.py` re-runs `massing.py` in-process, insets the skinned faces of `M_Main` by D = 0.30 m (not the south
face on Porter's link strip), and rebuilds every `ANSYS_HALL_*` child collection except `_MASSING`. It then saves the
.blend. The outer face of each skin stays on the lidar line (w = 0), so the openings get real reveals.

**Evidence.** The composition follows the BCJ project photos (bcj.com project page, 2019 photography):
- daylight view from the Maker Court looking east;
- dusk view from Hamerschlag (NW, high) over the high bay;
- view from the Mall with the east face above Porter's pavilion;
- interior views: the lounge's plain glass wall looking north, and the glass-walled walkway.

Google Street View at the court is dated Jul 2017, which is construction fencing only, so it was not usable. Nothing
was saved or traced. The render lock was held for the browser session and for every render.

**Correction to the Google 3D survey above.** The "dense vertical fins" read on the north face are the buff panels'
projecting-brick relief, not baguettes. The NW photo shows the north face as a buff panel with three tall slots, like
the west face. Terra-cotta baguettes appear only on the west prow, as horizontal sunshades.

Levels: L1 8.0 (court), L2 12.7, L3 17.2, L4 21.7. The glass top storey runs 22.0-26.0. A dark eave band runs from
26.0 to 26.72 and projects 0.4 m on the west, 1.0 m on the north (the 23-25 lidar returns north of the wall) and
0.1-0.25 m on the sides next to Porter.

| Face | What is modelled |
|---|---|
| W north part (u -15.25) | **Ground floor:** glazed storefront with a double door, transom 10.9. **Floors 2-3:** buff panel with relief ribs and two 2.2 m two-storey slots (13.0-21.3, at 31 % / 70 % of the panel, as in the photo). **Top:** recessed glass top storey that wraps the NW corner. **By the prow:** a 2.4 m full-height glass strip with dark slab bands. |
| W prow (u -16.65) and its 1.4 m north return | **Baguette bay (5.3 m):** full-height curtain wall with the main west entrance doors and slab spandrels. Horizontal terra-cotta baguettes (`MAT_TerraCottaBaguette`, 0.24 m pitch) cover floors 2-4 and continue past the roof as an open screen up to 27.9, as in the photos. **Buff block:** glass entrance and `SIGN_1` "Carnegie Mellon University / ANSYS HALL" over the doors, one tall slot near the SW corner, relief ribs. **North return:** glass. |
| S prow (v -369) and the u -13 return | Plain buff. They face the gap to Porter's link. |
| N (v -343.8, above the deck) | **Deck storey:** glazed 14.75-16.9, with a door onto the deck. **Floors 3-4:** buff panel with relief ribs and three two-storey slots. **East end:** a full-height glass strip. **Top:** glass top storey. The 0.2 m gap to the high-bay deck is covered at 14.75. |
| E (u 7.3 / 6.0) and the light gap | Buff with tall slots (4 + 3, 1.4 m wide) and the glass top storey, as seen from the Mall. One slot sits on the light-gap face. |
| High bay / decks (u -14.5) | Glazing stands proud of the massing face (glass +0.03): the high bay with a sectional overhead door to the Maker Court, the deck strip, and the north deck block with a door. A glazed wall runs along the walkway slot (v -333.8) and on the high bay's north face over the walkway landing. Dark fascias sit at deck level. |
| Rails | Glass guards (`MAT_GlassRail`, 1.07 m) on every deck edge, the walkway slot, the walkway landing (rail tops 12.57, lidar 12.6) and the stair well. Steel handrails run on the stair. |
| Stair | Ten 0.2 m precast steps over the `M_Ramp` wedge, down toward the court. |
| Roof | Eave/coping ring, a 1.8 m open steel fence around the equipment enclosure (Google 3D), four vent caps and a roof hatch. The massing's air handlers and fan stacks are kept. |

Collections: `ANSYS_HALL_FACADE_W/N/E/S` and `ANSYS_HALL_ROOFS` (these collide). Small parts are in
`ANSYS_HALL_MULLION_DETAIL`, `_BAGUETTE_DETAIL`, `_BRICK_DETAIL`, `_RAIL_DETAIL` and `_FENCE_DETAIL`. These carry
`cm_collide = 0`, and the window glass stays in the colliding skins. Materials: 8 in total, the 4 from the massing plus
`MAT_Glass`, `MAT_MullionDark`, `MAT_TerraCottaBaguette` and `MAT_GlassRail`.

**Sign style.** `SIGN_1` is a buff panel with the wording in glTF extras. The real letters are dark grey on the buff
masonry. The hero default style draws light letters, so the integrate step should add this to `data/signs.json`
(a shared file this lane does not edit):
`"ansys_hall": {"SIGN_1": {"style": {"font": "sans", "colour": "#3b3936", "background": "none", "align": "left"}}}`.

**Checks after facades:**
- `hero.mjs stats`: ok. 5,362 triangles, 8 materials, shadow proxy 296 tris, collider 3,298 tris.
- `hero.mjs verify`:

| metric | value |
|---|---|
| roof_residual_median_abs | 0.03 (unchanged) |
| roof_residual_p95_abs | 0.25 (0.21 after massing; target 1.0) |
| roof_bias_median | -0.02 |
| cells_model_only_beyond_1m | 0 |
| cells_lidar_only_beyond_1m | 705 (713 after massing; the eave and rails now cover a few edge cells) |
| iou_lidar_tolerant | 0.5816 (0.5764 after massing) |

The IoU gate still needs the `--accept-iou` waiver from the massing section.

**Check renders.** `render_view.py` cameras at eye height 1.6 m above the DEM, plus one high view:
- court looking east, eye (-127.9, -333.97, 8.96): matches the BCJ court photo;
- NW high view, matching the BCJ dusk photo;
- Mall deck looking south, eye (-96.16, -316.82, 16.6);
- court at the stair, eye (-115.38, -318.76, 9.37);
- Mall side looking west, eye (-55.52, -349.89, 15.25).

**Open items for review:**
- Floor levels are estimates. Bay widths come from the photos and are scaled to the lidar walls.
- The 1.4 m prow step may be the baguette screen standing proud rather than a wall step. It is modelled as a wall step,
  following the lidar.
- The ground floor of the east face and the south face on Porter's link are not visible in any imagery and are left plain.
- The high-bay glazing stands proud of the massing face (no reveal), because those faces were not inset.
