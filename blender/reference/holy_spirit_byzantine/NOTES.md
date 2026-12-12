# Holy Spirit Byzantine Catholic Church: massing notes (pass 1)

OSM `way/118675284` (OSM name "Holy Spirit Byzantine Church"), slug `holy_spirit_byzantine`, collection
`HOLY_SPIRIT_BYZANTINE`. 4815 Fifth Ave, at the north-east corner of Fifth Ave and Clyde St, Oakland. The lot runs
the whole block from Clyde St to Devonshire St. **Not CMU (`cmu:false`).**

## Building facts

- Ruthenian (Byzantine) Catholic parish church, Archeparchy of Pittsburgh. Designed by Williams, Trebilcock,
  Whitehead and Associates in a "modernist Byzantine" style. Begun 1960, dedicated 1962.
- Plan is a cross: a long nave plus a transept of the same width and the same ridge height. Low-pitch (20°) grey
  shingle gable roofs. The walls are tan / buff brick.
- **The church does not face Fifth Ave square-on.** The nave is turned 35° so that its west gable, with the large
  Venetian-glass **mosaic triptych** (Rudolph Rohn, early 1960s), faces outbound (east-bound) Fifth Ave traffic and the
  Fifth / Clyde corner. The mosaic shows the Trinity in the centre, Old Testament prophets on the left and Apostles on
  the right.
- The **south transept** front faces Fifth Ave. It has a small entrance block, and on its flat top ("the tray") sit
  **three small aluminium onion domes**. Fatherpitt jokes that the domes are "served on an hors-d'œuvre tray". The
  lidar shows the same entrance block with three domes on the **north** transept end as well, facing the parking lot.
- Sources for the manifest:
  - https://fatherpitt.com/?p=12571 (architect, dates, mosaic, the three domes)
  - https://catholicliturgicalarts.blogspot.com/2023/08/local-pittsburgh-church-mosaic-one-of.html (mosaic, Rohn)
  - https://gcatholic.org/churches/usa-03/17311
  - Google imagery is reference only. Street View checked: Fifth Ave Sep 2026, Clyde St Sep 2022. Google 3D
    obliques checked from the S, SW, N, NE and top-down.

## Frame

- `TH = 35.2°` CCW from east. In this frame the nave and transept roof edges are straight to ±0.15 m.
  - `u` runs along the nave, from the mosaic (west) front to the east end.
  - `v` runs along the transept, from the Fifth Ave (south) entrance to the north (parking) entrance.
  - `x = u cosTH − v sinTH`, `y = u sinTH + v cosTH`. The helper is `W(u, v)` in `src/massing.py`.
- **The OSM outline is offset about 1 m toward +v (north-west).** The lidar roof edges are at nave v 192.65 / 206.55
  (OSM 193.65 / 207.5). The model follows the lidar.
- Crossing (ridge intersection): u 215.95, v 199.6, which is xy (61.4, 287.6).
- Grade (DEM):
  - South lawn and Fifth Ave sidewalk: 4.3–4.5.
  - West plaza at the Clyde corner: 4.3.
  - East side (rectory yard): 3.2–3.5.
  - **North parking lot: 1.8–2.0.** About 2.5 m lower than the south, so the north side shows a taller base.
- The church floor / door landings are estimated at **≈ 5.9**: the west landing lidar top is 5.8–6.3, and Street View
  shows about 8–10 risers from the sidewalk on the west side and a long ramp on the south side.
- Lidar tools in `src/`:
  - `grid.py`: uv max-z grid.
  - `sec.py`: sections.
  - `edges.py`: edge finder.
  - `lidar_only.py`: approximates the lidar-only cells that verify counts.
  - `src/_pts.npy`: cached points.

## Massing objects (all in `HOLY_SPIRIT_BYZANTINE_MASSING`; z = NAVD88 − 272)

| Object | Plan (u, v) | Heights | Notes |
|---|---|---|---|
| `M_Nave` + `M_NaveRoof` | u 185.8..228.9, v 192.65..206.55 | eave 14.44, ridge 17.01 on v 199.6 | Gable roof, slope 0.37 (20°). The plan is the **roof edge**: Street View shows a small eave over a corbel-arch frieze, so the facade pass should set the wall plane about 0.2–0.3 m inside on the long sides. The gable ends (W mosaic front, E end) are flush. |
| `M_Transept` + `M_TransRoof` | u 209.05..222.85, v 186.65..212.6 | eave 14.46, ridge 17.01 on u 215.95 | Same section as the nave. Its gable ends face Fifth Ave (S) and the parking lot (N). |
| `M_SouthPorch` | u 213.5..218.6, v 184.75..186.95 | ground → 9.4 (flat "tray") | Fifth Ave entrance block below the big arched window. Light stone. Wooden doors, with steps and a long ramp (with rails) down to the sidewalk on the east side. |
| `M_Dome_S1..3` | u 214.25 / 216.0 / 217.8, v 185.7 | base 9.35, tops 10.67 / 11.5 / 10.67 | Three onion domes, aluminium / silver (`MAT_DomeSilver`). The centre one is bigger (r ≈ 0.65 m, the sides r ≈ 0.42). Each has a small cross on top (facade pass). |
| `M_NorthPorch` | u 213.1..218.5, v 212.3..214.55 | ground (≈ 2.0) → 9.4 | North entrance block on the parking lot. Same tray-and-domes pattern in the lidar. Low returns at 3.4–5.6 west of it (u 209–213, v 213–216.5) are probably steps or a stair wall up to the ≈ 5.9 floor (not modelled; facade pass). |
| `M_Dome_N1..3` | u 214.3 / 215.95 / 217.4, v 213.45..213.5 | tops 10.67 / 11.47 / 10.69 | As on the south. The centre dome reads a little wider (r ≈ 0.7). |
| `M_WestLanding` | u 183.0..186.1, v 193.2..204.0 | ground → 5.9 | Raised landing in front of the west doors. The wide stone steps descend west to the brick-paved corner plaza between low stone cheek walls with globe lamp posts (landscape / facade). |
| `M_WestCanopy` | u 184.0..186.0, v 196.8..202.4 | 9.0 → 9.4 | Flat projecting canopy over the wooden double doors, carrying small crosses on its front edge (Street View). |
| `M_SacristyS` + roof | u 222.65..228.6, v 187.75..192.85 | eave 9.3, peak 10.75 | One-storey block in the SE re-entrant corner. Low hip falling E (0.32) and S (0.36) from the transept / nave corner. Its east part (u 227–228.6, flat 9.3) is the link into the rectory. |
| `M_SacristyN` + roof | u 222.65..226.9, v 206.35..210.6 | eave 9.65, peak 10.75 | The same in the NE corner (falls E and N). |
| `M_Chimney` | u 226.9..228.3, v 198.0..200.7 | → 17.7 | Brick stack on the east gable, on the ridge line. |
| `M_Rectory` + `M_RectoryRim_S/N/W/E` | own frame 27.5°: p 200.6..214.4, q 209.6..225.3. Corners in uv about (226.6, 180.8), (240.6, 179.0), (242.7, 194.6), (228.7, 196.5) | flat roof 10.6, rim 11.75 | **Parish house / rectory: not in OSM, so nothing else in the sim draws it.** Two storeys, tan brick, flat roof with a raised fascia / rim, joined to the church by the low link. I modelled it because the lidar and imagery show it physically attached. Without it, 54 lidar-only cells drop IoU to 0.92. **The review may drop it if it is judged out of scope.** Its west edge is approximate (±0.5 m): the lidar there mixes the link (9.3) and the rim. |

There are 888 triangles in the massing, which is also the shadow-proxy source (budget 3k).

## Elevations for the facade pass

- **West (mosaic) front**, facing the Fifth / Clyde corner, xy ≈ (36.8, 270.2):
  - The gable wall is faced in light stone / cast stone.
  - Three tall round-headed arches fill it. The centre one is taller and reaches almost to the apex. Each holds a
    mosaic panel: Trinity (centre), prophets (left), Apostles (right).
  - Below them are wooden double doors under the flat canopy (`M_WestCanopy`). Small crosses stand on the canopy.
  - Three-bar (Byzantine) cross on the apex, top ≈ 19.3 (lidar), at u 186.1, v 199.6.
  - The mosaic must not be faked with strokes. A textured / coloured panel per arch is fine. If an inscription is
    added, use a `SIGN_*` panel only with legible real wording (none was legible).
- **Nave long sides** (S faces the Fifth Ave lawn, N faces the parking lot):
  - Tan brick, with flat pilasters dividing the bays.
  - A corbelled arcade frieze (a row of small round arches) runs under the eave.
  - Tall narrow round-arched windows, one per bay. Street View shows 3 bays between the west end and the transept on
    the south side, about 7 m apart.
  - On the north side the base is about 2.5 m taller because of the lower grade.
- **South transept front (Fifth Ave)**, xy ≈ (70.0, 275.5):
  - A large central round-arched window with stone tracery / mullions sits above the entrance block.
  - Two big blind round arches flank it, outlined in the brick.
  - The entrance block below carries the three domes.
  - Three-bar cross on the apex, top 19.6, at u 215.95, v 186.9.
- **North transept front:**
  - Likely mirrors the south: arched window, entrance block and three domes (lidar).
  - Cross top 19.5 at v 212.0.
  - Only seen at a distance in Google 3D, so this is less certain.
- **East end:** plain gable with the chimney. The sacristies and the link to the rectory fill both corners.
- **Rectory:**
  - Two storeys of tan brick with regular double-hung windows: 2 rows of about 4–5 on the Fifth Ave side.
  - Flat roof with a wide fascia.
  - Stone base / water table.
- Materials: `MAT_BuffBrick` (walls), `MAT_Limestone` (west front, trims, porches), `MAT_RoofShingleGrey` (roofs),
  `MAT_DomeSilver` (domes, metallic), `MAT_RoofMembraneDark` (rectory roof). Glazing must use `*Glass*` names.

## Lidar fit (`hero.mjs verify`)

| Metric | Value |
|---|---|
| `iou_lidar_tolerant` | 0.9726 |
| `roof_residual_median_abs` | 0.103 |
| `roof_residual_p95_abs` | 0.196 |
| `roof_bias_median` | −0.103 |
| `cells_lidar_only_beyond_1m` | 29 |
| `cells_model_only_beyond_1m` | 0 |

All gate and target thresholds hold.

- The remaining lidar-only cells are trees and shrubs:
  - The south lawn shrubs and tree in front of the Fifth Ave entrance (u 212–222, v 181–185, DSM 7.5–8.4).
  - The trees north of the north transept on the lot edge (u 216–224, v 218–221, DSM up to 18.6).
  - A lamp post or tree on the west plaza (u 181, v 202.8).
  - Low steps or walls at the north porch.
- The ridge is set at 17.01: the point medians give 16.95, and the 1 m max-surface DSM sits about 0.15 above the
  points on the 20° slopes. The remaining −0.10 bias is that DSM max-of-cell effect.

## Uncertainties

- The floor level (≈ 5.9) and the porch / landing heights below 9.4 are estimated. The lidar sees nothing under
  1.5 m above bare earth.
- The north entrance domes are read from the lidar only.
- The rectory's outline and its inclusion: see the table above.
- Small objects not modelled:
  - The low "brick" structure NW of the west front (u 179–184, v 208–211, z 5.6–8.1) is probably a shed / garage of
    717 Clyde, outside the footprint.
  - The stoop / canopy at the sacristy S door (u 223–225, v 186–187, z 6.0).

## Facades (pass 2)

Script: `src/facades.py`. It re-runs `massing.py` in-process without saving, then builds everything below and saves.
Run it with `blender -b blender/holy_spirit_byzantine.blend --python blender/reference/holy_spirit_byzantine/src/facades.py`.

Street View checked: Fifth Ave Sep 2026 at three points (in front of the south transept, mid-nave, and the Devonshire
corner) and the Fifth / Clyde corner Sep 2022. Reference only.

- **Massing touch-ups (no shape change):**
  - The six onion domes are rebuilt with 16 sides (same profile, centres and lidar tops).
  - The west gable faces of `M_Nave` / `M_NaveRoof` are recoloured to `MAT_Limestone`.
  - The rectory roof uses `MAT_RoofShingleGrey`, and its rim uses `MAT_Limestone` (the pale fascia seen in Street View).
  - Result: the model uses exactly 8 materials: `MAT_BuffBrick`, `MAT_Limestone`, `MAT_RoofShingleGrey`,
    `MAT_DomeSilver`, `MAT_StainedGlass` (the only glass), `MAT_DoorOak`, `MAT_IronBlack` and `MAT_Mosaic`.
- **Nave sides** (`FACADE_S` / `FACADE_N`, details in `TRIM_DETAIL` / `WINDOW_DETAIL`):
  - Bay divisions at u 186.7 / 192.6 / 198.08 / 203.57 / 209.05: a stone corner pilaster, a blank west bay, a downpipe,
    a window bay, a stone pilaster, a window bay, a downpipe, a window bay, then the transept. This matches Street View.
  - A corbel-table frieze of 3 round arches per bay on stone corbels (z 12.55–13.95) under the eave band, with grey
    gutters. One frieze bay sits east of the transept, above the sacristy roofs.
  - Three round-headed stained-glass windows per side (u 195.34 / 200.83 / 206.31, 1.6 wide, sill 6.8, head 11.3), with
    a lead grid (one bar and five transoms), a stone surround and sill, and a limestone apron panel down to 5.3.
  - Stone base course following the grade.
  - **The north side mirrors the south.** It was not seen from the street because trees block it. There is no basement
    fenestration modelled on the 2.0 m lot grade.
- **Transept arm side walls:** frieze, corner pilasters and gutters.
- **Transept fronts** (S on Fifth Ave, N on the lot):
  - Stone corner pilasters and stone rake coping.
  - The great round-headed window: 3.8 wide, sill 9.55 on the tray, head 16.2, with 4 lights, white mullions and
    transoms. Below the 14.1 transom the glass is knifed into the wall; the head is a pane 8 cm proud, in front of the
    roof's gable end.
  - Two big blind round arches outlined by a projecting brick order, down to the ground (centres u 211.55 / 220.35,
    head 14.9).
  - The tray gets a stone cornice slab with five relief crosses on its fascia, and a three-bar cross on each dome and on
    the apex (tops 19.6 S / 19.5 N).
- **West (mosaic) front** (`FACADE_W`):
  - A 0.25 m limestone facing slab with the three round arch openings, each with a stone archivolt.
  - The mosaic panels (`MAT_Mosaic`, a single light gold colour; no faked figures or lettering) sit 8 cm in front of the
    wall: side arches v 193.25–196.75 / 202.45–205.95 (sill 6.15, head 14.0); centre arch v 197.35–201.85 (from the
    canopy at 9.45 to a head at 15.85).
  - Four oak door leaves (v 197.75–201.45, 5.9–8.75), set 0.15 back under the canopy.
  - Five relief crosses and a small lamp on the canopy, rake coping, and the apex three-bar cross (top 19.3).
- **East end:** rake coping, a base course and a stone cap on the chimney.
  - The south sacristy has a side door at lawn grade with a stoop and flat hood, and a window.
  - The north sacristy has two windows to the lot and one to the east.
- **Rectory** (`FACADE_RECTORY`):
  - Two rows of rectangular windows (1.0 wide; sills 5.35 / 8.15) with stone sills, lintels and meeting rails: 6 + 7 on
    the Fifth Ave front, 4 + 4 on the east, 3 + 3 on the north.
  - A front door on Fifth Ave with two steps and a flat hood, and a base course.
  - The window counts follow the Street View pattern (pairs, with a single over the door). The exact positions are
    approximate.
- **Roofs:** ridge rolls on the nave and transept ridges (+0.05).

**Uncertain:**

- The north side and north entrance (lidar only).
- The exact floor level (5.9 is estimated).
- The real ramp layout. Street View shows a railed ramp leaving the landing to the east and turning toward Fifth Ave. It
  is modelled as two 1:12 runs with a landing.
- The rectory window positions.

## Entrances

| Entrance | Faces | Door (u, v) / xy | Sill | Approach (modelled) |
|---|---|---|---|---|
| West main doors under the mosaic (4 oak leaves) | Fifth / Clyde corner plaza | u 185.7, v 199.6 / (36.7, 270.2) | 5.9 | Landing (massing, 5.9). 9 risers of 0.181 (treads 0.32) between stone cheek walls down to the plaza at 4.27; the foot is at u 180.1, xy (32.1, 266.9). |
| South transept doors (2 oak leaves) | Fifth Ave lawn | u 216.05, v 184.75 / (70.0, 275.5) | 5.9 | Landing u 212.9–219.2, v 182.95–184.75. 8 risers of 0.183 down to the lawn at 4.43, with rails on both sides; the foot is at v 180.55, xy (72.5, 272.1). Ramp: run 1 east (u 219.2→224.9, v 182.95–184.45, 1:12) to a landing (u 224.9–226.4) at 5.42, then run 2 south (1:12) to the lawn at v 168.7, z 4.48, xy (87.1, 267.9). Railed. |
| North transept doors (2 oak leaves) | parking lot | u 215.8, v 214.55 / (52.7, 299.7) | ≈ 2.05 (lot grade + 0.15) | 1.2 m stoop. Lidar only: the doors may in fact sit higher with a stair. |
| South sacristy side door | Fifth Ave lawn (east part) | u 223.9, v 187.75 / (74.7, 282.5) | ≈ 4.55 | Stoop with a flat hood. |
| Rectory front door | Fifth Ave | s 4.9 along the rectory front, ≈ u 231.5, v 180.2 / (85.3, 280.6) | 4.6 | 2 risers and a flat hood. |

The collider keeps every riser at 0.18–0.19 and the ramps at 1:12, so all of them are walkable to the closed door.

## Landscape hand-off

- **West corner plaza** (u 172–183, v 192–207, xy around (25–37, 255–272), grade 4.0–4.35):
  - Brick paving.
  - The lower terrace with its own stone cheek walls and the lower flight down to the Fifth / Clyde corner sidewalk.
  - More globe lamp posts. Two are modelled at u 181, v 196.4 / 202.8; the second matches a lidar return.
  - The small parish sign at the Fifth Ave edge.
- **South lawn** (between the south transept and Fifth Ave, v 160–184):
  - The walk from the step foot (xy 72.5, 272.1) to the Fifth Ave sidewalk.
  - The ramp foot (xy 87.1, 267.9) to the sidewalk.
  - The wooden three-bar cross on the lawn in front of the west bay of the transept.
  - The shrub beds along the nave and porch (lidar-only cells, u 212–222, v 181–185).
- **North lot:**
  - The path from the north doors to the parking lot.
  - The low structure / stair returns at u 209–213, v 213–216.5 (z 3.4–5.6).
  - The trees on the lot edge.

## Export pass correction (rectory)

The rectory's lidar edges are straight in the world frame (x / y), not in the 27.5 deg frame used above. In
`src/massing.py` it is now an L (`RECT_RING_XY`, wall lines) under a sloped metal mansard skirt (`M_RectorySkirt_*`), with a
chimney and the `M_RectoryLink` to the south sacristy. The (p, q) helpers are kept with `TH_R = 0`. See REVIEW.md,
"Fixes after review".
