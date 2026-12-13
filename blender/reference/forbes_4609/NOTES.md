# Pepper Space, 4609 Forbes Avenue (`forbes_4609`, OSM way/172658860): massing notes

Not CMU (`cmu:false`). The tenant is **Pepper Space**, a Sichuan / Chinese restaurant (OSM amenity=restaurant,
cuisine=chinese). Street View (Nov 2024) confirms it: the black fascia sign reads PEPPER SPACE and the door transom
reads 4609. It stands on the north side of Forbes Ave, east of S Craig St, in this row (west to east): the Starbucks
corner block (craig_428_starbucks hero), the Joseph Stern Building (way/172661098, tall, procedural), **Pepper Space**,
Chipotle (forbes_4611_chipotle hero, party wall), Zebina Way, and the forbes_4615 hero.

Published sources: none found (no architect or date). The sources used are the lidar, Google Maps 3D (8 headings plus
top-down, Dec 2026 session) and Street View (Nov 2024: pano mpxxYNBkDF-7xdRi640ykg on the south side of Forbes, about
world (-226.9, -57.6), headings 330-0, fov 40-80). From its look this is an older two-storey commercial building with
a one-storey storefront addition built out to the sidewalk and a one-storey kitchen behind; the front was reclad in
white panels.

## Frame

- Grid G = the **forbes_4611_chipotle grid**, so the shared party wall is one line in both heroes: origin
  O = (-223.20, -49.50), rotated TH = 2.5 deg. u = dx cos + dy sin (+u = east, toward Chipotle); v = -dx sin + dy cos
  (+v = north, away from Forbes). **Pepper Space lies at negative u**: u -8.05..0.09. Heights are absolute Z
  (NAVD88 - 272).
- World corners of the measured outline (u -8.05..0.09, v -0.20..26.15): SW (-231.23, -50.05), SE (-223.10, -49.70),
  NE (-224.25, -23.37), NW (-232.38, -23.73).
- The OSM outline (u -7.94..-0.35 at the front, -9.05..-0.50 at the back; v 0.77..28.19) is about 1 m north of the
  real building, as for Chipotle. The model follows the lidar.
- Ground (DEM): Forbes sidewalk 2.92-3.10 along the front (higher at the west end); inside the lot the ground rises to
  about 4.0 at v 20 and 5.3 at the rear wall; 5.7 behind it. Z_BASE = 2.62.

## The building (`src/massing.py`, collection FORBES_4609_MASSING, 20 objects, 248 tris)

| object | u | v | Z top | note |
|---|---|---|---|---|
| M_Front | -8.05..0.09 | -0.20..3.30 | 6.76 roof (plane, 128 returns, med abs res 0.035) | one-storey storefront block, white panel front, light roof |
| M_Parapet_F | full width | -0.19..0.30 | 8.02 | front parapet / sign wall (top returns p90 7.94-8.04) |
| M_Upper_Slope | full width | 3.30..5.30 | 9.90 -> 10.22 | upper block's front wall (to 9.90) and a roof strip rising to the main roof |
| M_Upper_Main | L-shape -8.05..0.09 | 5.30..20.35 | 10.31 (1065 returns, med 0.015, p95 0.051) | two-storey main block, light / silver roof |
| M_Upper_SE1..3 | -3.05..0.09 | 15.35..20.35 | 9.88 / 9.58 / 9.06 | SE lower roof, falls toward Chipotle's wall (profile 9.88 at u -3.05, 9.58 at -1.40, 9.06 at -0.80 and east) |
| M_Upper_RearCoping | -8.04..-3.05 | 20.00..20.34 | 10.45 | coping on the upper block's rear wall |
| M_Rear | full width | 20.35..26.15 | 6.80-6.84 (219 returns, med 0.034) | one-storey kitchen block, dark roof |
| M_Rear_Coping | full width | 25.75..26.14 | 7.30 | low rear parapet |
| M_RTU_1 | -5.85..-3.55 | 12.95..15.15 | 11.15 | rooftop unit on the main roof (excess 0.5-1.0) |
| M_RoofCurb | -6.60..-2.40 | 5.30..5.85 | 10.46 | raised curb / hump at the top of the slope strip |
| M_Vent_1 | -8.04..-7.45 | 4.60..5.15 | 11.10 | brown turbine ventilator against Stern's wall (Street View) |
| M_RTU_F | -3.70..-1.35 | 2.35..3.29 | 7.55 | low box on the front roof against the upper wall |
| M_Duct_R | -7.45..-2.25 | 21.55..22.95 | 8.20 | long duct box on the rear roof (silver duct in Google 3D) |
| M_RTU_R1 | -7.60..-6.35 | 25.15..26.10 | 8.00 | unit at the rear wall |
| M_RTU_R2 | -3.70..-2.70 | 24.60..25.95 | 7.32 | small unit |
| M_PartyWall_W_Slope / _Main / _Rear | Stern's OSM edge to -8.04 | 3.49..26.15 | 3 cm under our roofs | filler toward the procedural Stern Building, see below |

Measurements: `src/prof.py` writes `_pts.npy` (points in G) and prints max-Z maps; the profiles and fits quoted in
`massing.py` were made with numpy one-liners over `_pts.npy`; `src/lidar_only.py` classifies the IoU misses.

- West line u -8.05: Stern's east wall (its wall / parapet returns above Z 11 reach u -7.9..-8.1). Our roof returns
  start at u -7.8..-8.1.
- East line u 0.09: Chipotle's measured west face is u 0.10. Our roof returns stop at u -0.5..-0.75 because
  Chipotle's taller wall (12.86) hides the strip from the scan. That strip is not an alley.
- Front v -0.20: the front-parapet returns reach v -0.14..-0.25 in every 1 m bin. Chipotle's front ended up at
  v +0.02 after their facade pass, so our front stands about 0.2 m proud of theirs. The Street View photo shows them
  roughly flush, so ±0.15 m.
- Rear v 26.15 is the least certain line (±0.4 m). The low-roof returns end at v 25.3-25.8 and the rear coping / unit
  returns at 26.06. North of that the bare earth is 5.3-5.7, so a roof at 6.8 would fall under the 1.5 m class-1
  floor and the scan cannot show it. The OSM rear edge (27.4-28.2) is about 1 m north of the real building, the same
  shift as at the front, which gives 26.4-27.2. Google 3D shows the rear block ending a little south of Chipotle's
  rear block (v 28.45).

## Elevations (for the facade pass)

**South (Forbes Ave), the only street front.** The heights below are scaled off the head-on Street View, about
62 px/m on the 8.1 m front, ±0.15 m:

- Cladding: flat white panels, sidewalk to coping (2.95 to 8.02), with thin joints. A narrow white pier at each end
  (u -8.05..-7.6 and about -0.4..0.09). The panels return a few cm at the Stern side.
- Fascia sign: **SIGN_1**, a black box panel u about -6.73..-2.97, Z about 6.30-7.60, standing about 0.1 m proud.
  Text `PEPPER SPACE` in white capitals, with a second line of three Chinese characters under it (川 悦 and a third
  character I could not read with certainty; 荟 or 菑). The round red / white pepper logo at its left end is artwork,
  so do not trace it. Either leave a plain dark-red disc panel there, or start the text panel to the right of it.
  Check that `src/render/text.ts` can draw CJK glyphs before adding the second line (`PEPPER SPACE\n^川悦…`). If it
  cannot, use `PEPPER SPACE` alone.
- Storefront, Z about 2.95-5.40, dark-bronze / black aluminium:
  - a single glass door at the west end, u about -7.49..-6.44;
  - a transom light over the door, Z about 4.66-5.37, with the white number **4609** on it (a small SIGN_2, text
    `4609`);
  - fixed lights to the east, u -6.44..-0.6, with mullions at about u -5.8, -4.5, -3.6, -3.2, -1.9 (±0.2), full height
    over a low kick plate. Wood-look panelling and a menu board show behind the glass; they are interior and need no
    modelling.
- Above the parapet, set back 3.5 m, is the white-painted front wall of the upper block (to 9.90). Its top edge reads
  as a dark sloped metal flashing, which is the roof strip rising to 10.22. No windows show on it from the street.
  Google 3D (heading 0) suggests a dark band, which may be a ribbon window. Treat that as uncertain. Plain painted
  wall is the safe choice.
- The brown turbine ventilator (M_Vent_1) shows from the street against Stern's wall above the front roof.

**West and east** are party walls. Stern (to 17-19) and Chipotle (12.86) are both taller everywhere, so no west or east
wall of Pepper Space is visible except the narrow SE lower-roof edge against Chipotle.

**North.** The upper block's rear wall (v 20.35) is exposed above the kitchen roof, Z 6.8 to 10.45. It shows grey /
white painted in Google 3D. The kitchen block's north wall is not seen; it stands only about 1.5 m above the rear
ground. Treat it as painted block with a plain steel door.

**Roofs.** The front low roof and the main roof are light (silver-coated membrane, patchy in the top-down). The
kitchen roof is dark. The units and the duct are grey metal.

### Entrance

| entrance | face | where (G) | sill | notes |
|---|---|---|---|---|
| main door | south (Forbes) | u -7.49..-6.44, v -0.20 | sidewalk, about 3.0 (DEM 3.02 in front of it) | single glass door, flush with the sidewalk; no steps seen |

## Neighbours and coordination (read before integration)

- **forbes_4611_chipotle** keeps a party-wall filler (`M_PartyWall_WF` top 10.25, `M_PartyWall_WR` top 7.40) between
  the OSM party line (u -0.50..-0.35) and its wall at u 0.10. It was made for a procedural Pepper Space, and its own
  NOTES say to remove it if Pepper Space became a hero. With this hero in place the filler stands as a 0.6 m wide
  wall 1.2-2.2 m above our front roof (8.0-10.25 over v -0.2..3.3) and 0.6 m above our kitchen roof, and its rear
  part runs 2.3 m past our rear wall. **The Chipotle lane or the integrator should delete those two objects** (or
  lower them to our roof lines) when both heroes go in. This lane does not edit Chipotle's files.
- **Joseph Stern Building** (procedural): its OSM east edge runs from u -7.94 (front) to -9.05 (rear), up to 0.95 m
  west of its real wall, which would leave an open slot over our roofs. The three `M_PartyWall_W_*` fillers close it
  3 cm under our roof lines. If Stern is ever made a hero, delete them.
- Do not hide any procedural neighbour: `hideProcedural` stays empty.

## Lidar fit (`node scripts/hero.mjs verify forbes_4609`)

Roof residual median 0.042 m, p95 0.416 m, bias -0.04 m, model-only cells beyond 1 m: 0, cells compared 65. The worst
residuals are DSM edge smear at the SE lower roof (the 1 m DSM cells mix the 10.3 main roof and the 9.06 strip) and
around M_RTU_1.

`iou_lidar_tolerant` is 0.415, because the 6 m window around an 8 m wide outline is mostly neighbours.
`src/lidar_only.py` attributes all 352 lidar-only cells:

- 147 the Joseph Stern Building (140 inside its OSM outline, plus 7 on its front, which stands about 1 m south of its
  OSM edge);
- 143 Chipotle (129 inside its OSM outline, plus 14 where the hero's real front and east faces lie outside it);
- 34 Union Grill (behind Stern, to the NW);
- 23 behind the rear wall: trees, and the yard structure with a 9.0 roof behind Stern / Pepper Space;
- 5 on the Forbes Ave sidewalk (pole, streetlight, street tree).

With those removed the tolerant IoU is 0.997 and 0 cells are unexplained. Verify and export therefore need:

```
--accept-iou "lidar-only cells are all neighbours: the Joseph Stern Building (way/172661098) and Chipotle (way/171843174, forbes_4611_chipotle hero) across the party walls, Union Grill behind Stern, trees and a yard structure behind the rear wall, and the Forbes Ave pole/street tree (src/lidar_only.py: 0 unexplained); model-only cells 0"
```

## Uncertainties

- Rear wall line (±0.4 m, see above) and the kitchen block's north elevation (not seen).
- What M_RoofCurb is (a hump, curb or skylight frame, 0.15 m high). The lidar is clear about its size, not its type.
- The upper block's front-wall windows (none seen from the street).
- The third Chinese character on the sign.

## Facades (`src/facades.py`)

Re-runnable: it re-executes `massing.py` (no save), rebuilds every other child collection of `FORBES_4609`, adds box
UVs, runs the lidar check and saves. Evidence: Street View Nov 2024, pano mpxxYNBkDF-7xdRi640ykg (heading 350 fov 60,
the whole front; heading 10 pitch 20, the upper block, the eave and the turbine vent), checked in one Chrome session
inside the render lock (Dec 2026). Heights are scaled off the head-on view at about 69 px/m between the sidewalk (3.0)
and the coping (8.02), ±0.15 m. The same scale reads Chipotle's canopy at 6.0-6.2 against its measured 5.86-6.17.

**Change to the massing:** the Forbes faces of `M_Front` and `M_Parapet_F` are pulled back 0.20 m to v 0.00
(FRONT_SHIFT, done by facades.py at run time; massing.py itself is unchanged). The white panel skin goes on at
OFF = 0.20, so its plane is the measured front (v -0.20) and the storefront glass sits 0.16 m behind it (glass plane
v -0.04). The footprint and the lidar fit are unchanged.

Collections: `FORBES_4609_FACADE_S` (skin, storefront glass, curb, threshold), `FORBES_4609_TRIM_DETAIL` (frames, door
leaf, joints, eave fascia, vent pipe; `cm_collide = 0`), `FORBES_4609_SIGN_DETAIL` (sign cabinet, SIGN_1..3),
`FORBES_4609_ROOFS` (copings, base flashing), `FORBES_4609_ROOF_DETAIL` (louvres, fan grilles, duct seams, turbine vent,
vent stack).

**South (Forbes Ave):**
- Flat white panels (MAT_WhitePanel) from below the sidewalk to the parapet top 8.02, with returns at both ends. The
  east return shows 0.12 m because Chipotle's skin plane is at v -0.08. Dark joints continue the storefront jambs up to
  the coping (u -7.47, -0.62), plus one east of the sign (u -3.00). The piers read as plain white in the photo, so they
  get no horizontal joints.
- Dark bronze coping (MAT_DarkBronze) on the parapet, 8.02-8.07, 3 cm over the skin face.
- Storefront u -7.47..-0.62, from the sidewalk to the head at 6.03, dark bronze frames:
  - a single glass door u -7.47..-6.50, with a vertical pull handle on the east stile (photo) and the threshold on the
    sidewalk;
  - a narrow sidelight to u -6.03. The door and sidelight share a transom bar at sill + 2.20 (5.26; photo 5.19);
  - a wide post at u -6.03..-5.87;
  - five fixed lights with mullions at u -4.69, -3.88, -3.42 and -2.15. A narrow 0.35 m light sits between -3.88 and
    -3.42, as in the photo;
  - a grey concrete curb 0.25 m high under the lights (MetalGrey stands in for the concrete, to keep 7 visual
    materials);
  - the NOTES' first estimate of the storefront head (5.40) was low. The photo gives 6.03, which is consistent with
    the door head and with Chipotle's canopy.
- Sign: a black cabinet u -6.75..-3.05, Z 6.30-7.67, 0.12 m proud, with:
  - `SIGN_1` = `PEPPER SPACE\n^川悦喆` on its face to the right of the logo (u -5.45..-3.13);
  - `SIGN_3` = the round logo, as a plain white disc of r 0.58 (the white swirl is its main colour; the red pepper is
    artwork and is not traced), with a `(...)` note;
  - `SIGN_2` = `4609`, white numerals on the transom glass over the door (u -7.30..-6.86, Z 5.48-5.72).
- Third character: at full zoom it reads as 士士 over 口口, which is **喆** (moderate confidence; 囍 has more strokes).
  CJK check: src/render/text.ts draws with canvas `fillText` in the face's CSS font stack, so CJK falls back to a system
  font. craig_400's `芋见 BAO` (data/signs.json) already relies on this.
- **Integrate: data/signs.json entries for forbes_4609** (lanes do not edit it):
  - SIGN_1: `{ "font": "sans-bold", "colour": "#ffffff", "background": "none", "align": "center" }`;
  - SIGN_2: `{ "font": "sans", "colour": "#ffffff", "background": "none", "align": "left" }`.
  Unstyled, the hero default (#f2f2f2 sans, no background) is also right for both.

**Upper block front wall** (v 3.30, visible over the parapet, Z 6.76-9.90): the massing's painted face, plus:
- a dark bronze eave fascia along the top (9.64-9.96, 0.20 m out): the roof strip's edge, brown in the photo;
- the grey vent pipe on the wall at u -2.60, with its stub into the wall at about 8.0.
No windows (none in Street View).

**North:** the upper block's rear wall above the kitchen roof, and the kitchen block's rear wall, are plain painted
massing faces with grey metal coping caps. Neither is seen from a public view. **No rear door:** the kitchen roof
(6.8) stands only 1.5 m over the yard ground (5.3), so no door fits there. The kitchen is probably reached from inside
or through the yard at a lower level that the DEM does not show.

**West / east:** party walls, hidden by Stern (17-19) and Chipotle (12.86). No facade.

**Roofs:**
- Grey base flashing (0.25 m) round the front roof well and the kitchen roof.
- Louvre panels and fan grilles on M_RTU_1, M_RTU_F, M_RTU_R1 and M_RTU_R2, and raised seams on the kitchen duct box.
- The brown turbine ventilator by Stern's wall: the massing box is cut down to a curb at 10.40, then a round stack,
  the turbine head and a cap at the measured top 11.10.
- A small black vent stack on the main roof near the front (u -5.0, v 6.1, to 10.80; seen in Street View).
- The kitchen roof's rear coping cap is flush with the rear wall and tops at 7.31. That roof is only about 2.0 m over
  the yard, right at verify's coverage threshold, and a 7.35 cap made one rear cell count as model-only.

### Entrances

| entrance | face | where | sill | notes |
|---|---|---|---|---|
| main door | south (Forbes Ave sidewalk) | G u -7.47..-6.50, glass at v -0.04; world door centre about (-230.17, -50.00) | 3.059 (REF_terrain 3.04 on the sidewalk in front) | single glass door, flush with the sidewalk, 0.16 m recess from the skin to the glass, a metal threshold; no steps or ramp |

Walk-in check for integrate: start on the sidewalk at about world (-230.24, -51.50), hold KeyW heading north. The player
should stop at the glass at the door.

### Landscape hand-off (not in the hero)

- The Forbes Ave sidewalk in front (2.99-3.07).
- A steel sidewalk vault grate in front of the east lights, about G u -3.4..-1.8, v -1.3..-2.0 (Street View; position
  ±0.5 m).
- The utility pole, with the no-parking sign, at the curb in front of the Pepper Space / Chipotle party line, and the
  street tree near Stern (these are the lidar-only Forbes cells in src/lidar_only.py).

### Facade-pass lidar fit and budget

`node scripts/hero.mjs verify forbes_4609 --accept-iou "<the waiver above>"` gives:
- ok=true, gate_missed=[], targets_missed only iou_lidar_tolerant;
- roof_residual_median_abs 0.042, p95 0.416, bias -0.039;
- cells_model_only_beyond_1m 0, cells_compared 65;
- iou_lidar 0.3038, iou_lidar_tolerant 0.4161 (massing pass 0.4152; no regression).

`hero.mjs stats`: 800 triangles, 29 mesh objects, SHADOW 244 tris, COLLIDER 680 tris, ok. Visual materials (7):
MAT_WhitePanel, MAT_PaintedMasonry, MAT_RoofMembraneLight, MAT_RoofMembraneDark, MAT_MetalGrey, MAT_GlassDark,
MAT_DarkBronze. Sign-only: MAT_SignDark, MAT_SignWhite.

Renders: `renders/fac_front.png` (the pano spot, eye 1.6 m), `fac_se.png`, `fac_sw.png`, `fac_door.png`,
`fac_aerial.png`. These matched the Street View on the storefront head, the sign band and the mullion rhythm, within
about 0.1 m at the facade.

### Still open for integration

- Chipotle's `M_PartyWall_WF` / `M_PartyWall_WR` must be removed or lowered (see "Neighbours and coordination"). Its
  brick strip on the filler's Forbes face lies behind our east pier, so it is hidden.
- The rear wall line (±0.4 m) and the kitchen block's north elevation are still unseen.
