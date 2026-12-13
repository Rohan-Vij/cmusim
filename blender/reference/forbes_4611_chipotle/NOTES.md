# Chipotle, 4611 Forbes Avenue (`forbes_4611_chipotle`, OSM way/171843174): massing notes

Not CMU (`cmu:false`): a Chipotle Mexican Grill (OSM amenity=fast_food, brand Chipotle). It stands on the north side of
Forbes Ave, east of S Craig St. Neighbours: Pepper Space (way/172658860, procedural, party wall) to the west, then the
Joseph Stern Building and the Sushi Fuku / Starbucks corner block. To the east is Zebina Way, a narrow alley, with the
forbes_4615 hero beyond it. The user asked for this building by name. Signage must be real font glyphs; do not trace
the round logo artwork.

Published sources: none found (no architect or date). The sources used are the lidar, Google Maps 3D (8 headings plus
top-down, Dec 2026 session) and Street View (Nov 2024: head-on from 4608 Forbes at heading 0, from the SE at 4612 Forbes
at heading 310, and from the SW at 4607 Forbes at heading 40). From its look this is a recent reclad: flush white
aluminium-composite panels on an older two-storey infill.

## Frame

- Grid G: origin O = (-223.20, -49.50), the front SW corner, rotated TH = 2.5 deg.
  u = dx cos + dy sin (+u = east, toward Zebina Way); v = -dx sin + dy cos (+v = north, away from Forbes).
  **The front (Forbes Ave) is the SOUTH face, at v = -0.42.** Heights are absolute Z (NAVD88 - 272).
- World corners of the measured box (u 0.10..6.00, v -0.42..28.45): SW (-223.08, -49.92), SE (-217.19, -49.66),
  NE (-218.45, -20.82), NW (-224.34, -21.07).
- The OSM outline is about 1.2 m short at the front (its front edge is at v 0.9..1.3) and 0.5 m west on the party
  wall. The model follows the lidar.
- Ground (DEM): Forbes sidewalk 2.87-2.96 along the front; Zebina Way rises from 2.93 at the front to 3.6 at v 16 and
  5.3 at the rear corner; north of the rear wall it is 5.8. Base Z_BASE = 2.57.

## The building (`src/massing.py`, collection FORBES_4611_CHIPOTLE_MASSING)

| object | u | v | Z | note |
|---|---|---|---|---|
| M_Front | 0.10..6.00 | -0.42..15.35 | 2.57 to roof 11.82 front, 11.52 back | two-storey front block, white panels |
| M_Parapet_FW / FE / FS / FN | 0.75 W, 0.72 E, 0.85 S, 0.65 N thick | ring | roof-0.1..12.86 | parapet ring; dark roof well inside |
| M_Rear | 0.10..6.00 | 15.35..28.45 | 2.57 to roof 7.60 front, 7.35 back | one-storey kitchen block, dark siding |
| M_Parapet_RW / RE / RN | 0.75 / 0.72 / 0.73 thick | ring | roof-0.1..9.00 | the front block's back wall closes the S side |
| M_PartyWall_WF / WR | OSM party line (u -0.50..-0.35) to 0.11 | full length | 2.57..10.25 / 7.40 | filler toward the procedural Pepper Space, see below |
| M_RTU_1 | 1.65..4.35 | 21.55..23.70 | 8.85 | condensing unit |
| M_RTU_1b | 2.00..4.40 | 20.00..21.55 | 8.50 | lower unit in front of it |
| M_RTU_2 | 2.25..4.75 | 25.30..26.90 | 8.64 | |
| M_RTU_3 | 3.95..5.40 | 16.00..19.60 | 8.96 | unit / curb against the east parapet |
| M_RTU_4 | 4.00..5.40 | 19.60..21.20 | 8.70 | |
| M_RTU_5 | 1.20..2.55 | 17.75..19.10 | 9.25 | tall fan / hood |
| M_RTU_6 | 0.90..2.00 | 19.80..21.10 | 8.05 | low box / curb |
| M_Stack_1 | 1.75..2.30 | 24.05..24.85 | 9.70 | kitchen exhaust stack |
| M_Vent_2 | 4.40..5.02 | 24.15..24.70 | 8.60 | |
| M_Vent_F | 4.80..5.15 | 12.55..12.95 | 12.30 | the only object on the front roof |
| M_WallBox | 3.70..5.25 | 15.33..15.85 | 10.20..10.92 | box on the front block's back wall, above the rear roof |

Measurements (in `src/`: `prof.py` writes `_pts.npy` and prints maps, `rtu.py` prints the rooftop clusters,
`lidar_only.py` classifies the IoU misses):

- Front-block roof plane: lstsq over 613 returns, median |res| 0.024 m. It falls 0.3 m to the back, so it drains
  toward the rear block. Rear roof: 307 returns, median |res| 0.046 m, falling 0.25 m to the north.
- Parapet tops: p50 12.85 W / 12.83 E / 12.88 S and back, and 9.00 on all three rear walls. The spread of the
  parapet-top returns makes the walls 0.65-0.85 m thick at the top. That is thick, but it holds on every side.
  Google top-down shows a wide light coping ring around the dark roof well.
- The empty strip at u -0.6..0.1 between Pepper Space's roofs and our west parapet is our taller wall hiding Pepper
  Space's roof edge from the scan. It is not an alley.

## Elevations (for the facade pass)

**South (Forbes Ave), the only street front.** Height from the sidewalk (2.95) to the coping (12.86) is 9.9 m. The
heights below are scaled off the head-on Street View, ±0.2 m:

- Cladding: flush white / light-grey aluminium-composite panels with thin dark reveals. Vertical joints at about
  u 0.8, 3.3 and 5.5; horizontal joints at about Z 7.6, 8.8, 10.4 and 11.6. The panels wrap round both front corners.
- Storefront, Z 3.0-6.1: dark-framed (black) aluminium glazing over almost the full width, with a single glass door at
  the west end (u 0.3..1.8) and fixed lights to u 5.4. Low panel kick plate. A white panel strip at each side.
- Canopy at Z about 6.15: a flat dark-grey / black steel canopy across the full width, projecting about 1.0-1.2 m over
  the sidewalk, with a thin fascia (about 0.25 m). No lidar returns, because it is under the lidar's 1.5 m floor at
  the sidewalk edge, so take it from the photo.
- Transom band, Z 6.4-7.1: a ribbon of 4 dark-framed lights, u 0.6..5.3, right above the canopy.
- Upper window, Z 8.9-10.8: one large window of 4 equal lights (dark frames), u 0.95..5.35. The second floor.
- Blade sign: a red vertical box sign at the SE corner beside the upper window, Z about 8.9-11.1, projecting about
  0.5 m south of the face (lidar returns Z 8.7-10.5 at u 5.4-5.7, v -0.45..-0.55). It reads **CHIPOTLE** stacked
  vertically, in white capitals, on both faces (E and W). Make it `SIGN_1`, a thin red box (about 0.12 m x 0.5 m x
  2.2 m), with text `C\nH\nI\nP\nO\nT\nL\nE` or a style that rotates the text, whichever `src/render/text.ts` supports.
  Check `data/signs.json` examples.
- Window graphic: the round red Chipotle logo on the storefront glass right of the door is artwork, so do not model
  it. If a sign is wanted there, use a small dark-red disc-shaped panel, `SIGN_2`, with the text `CHIPOTLE\n^MEXICAN
  GRILL` in white. That is real font glyphs, not a traced logo.
- Address: no legible street number in the 2024 imagery. Leave it out, or use a `(4611)` note panel.

**East (Zebina Way).** White panels for the first ~4-5 m from the front corner (v -0.42..about 4.5). Behind that, the
whole front block and the rear block are dark-grey ribbed metal siding (vertical ribs), with no windows seen. A
service door on the rear block toward Zebina Way is likely but not seen. Zebina Way is a narrow paved alley. Between
our wall (u 6.0) and the forbes_4615 west terrace (u about 7.5-8) there is a fence along the alley behind the building
(lidar Z 7.0-7.1 at u 6.0-6.5, v 28..31). That is landscape, not this model.

**West.** Party wall with Pepper Space. Above Pepper Space's roof (10.3 front, 7-9.7 rear) the exposed upper wall of
the front block, Z 10.3-12.86, shows from the west. Clad it as plain light panel or painted block (in Google 3D it is
light grey).

**North (rear).** Not seen in Street View. In Google 3D it is a dark wall with the 9.00 parapet. Treat it as dark
siding with a plain steel door.

**Roofs.** Both are dark membrane (MAT_RoofMembraneDark) inside light coping. The parapet coping and the front block's
top inner faces read light grey. Rooftop units are grey metal.

## Notes and uncertainties

- Floor levels: the ground floor is at the sidewalk (about 3.0). The second floor is at about 7.6 (between the transom
  band and the upper window). The rear block is one storey at ground-floor level, with its roof at 7.4-7.6, so its
  north wall shows only about 1.6 m of wall plus the 1.5 m parapet above the rear ground (5.8).
- M_PartyWall_WF / WR: Pepper Space is procedural and ends on the OSM party line, 0.45-0.6 m west of our measured west
  face. The filler slab closes the street-level slot. Its tops (10.25 front, 7.40 rear) stay under Pepper Space's lidar
  roofs and our own roofline. If Pepper Space is ever made a hero, the two walls meet on the real line (about u 0.1),
  so remove the filler then.
- M_WallBox: flat returns at 10.83-10.93, 0.4 m out from the back wall. The rest of it is not seen, so it is modelled
  as a hung box 0.7 m deep (possibly an exhaust hood or a duct).
- The rear-block rooftop units are merged boxes. The lidar does not separate the units in the group at v 20-23.7.

## Lidar fit (`node scripts/hero.mjs verify forbes_4611_chipotle`)

Roof residual median 0.05 m, p95 0.49 m, bias -0.04 m, model-only cells beyond 1 m: 0. Only 26 cells are compared,
because a 6 m wide building leaves only its centre strip clear of the edge filter.

`iou_lidar_tolerant` is 0.508 because the 6 m check window around this narrow outline is mostly neighbours.
`src/lidar_only.py` attributes all 227 lidar-only cells:

- 124 Pepper Space (inside its OSM outline), plus 3 on its front sign band just outside it;
- 86 the forbes_4615 hero across Zebina Way (its lidar box is 2.4 m west of its OSM outline, plus its west terrace
  railing);
- 5 on the Forbes Ave sidewalk (the utility pole with streetlight and the street tree in front of Pepper Space);
- 7 behind the rear wall (the tree NW of the building, crown 13.9, and rear-yard objects behind Pepper Space);
- 2 on the 4615 OSM outline.

With those removed the tolerant IoU is 1.0. Verify and export therefore need:

```
--accept-iou "lidar-only cells are all neighbours: Pepper Space (way/172658860) across the party wall, the forbes_4615 hero across Zebina Way (its lidar box sits 2.4 m west of its OSM outline) with its west terrace railing, the Forbes Ave pole/street tree and the tree behind the rear wall (src/lidar_only.py: 0 unexplained); model-only cells 0"
```

With it, `hero/verify.json` is ok. Massing triangles: 264 (`hero.mjs stats`, shadow 264 / collider 264).

## Facades (`src/facades.py`)

Re-runnable: it re-execs `massing.py` (no verify / save), rebuilds every non-massing child collection
(`FACADE_S/E/N/W`, `ROOFS`, `TRIM_DETAIL`, `ROOF_DETAIL`, `SIGN_DETAIL`), adds box UVs, runs the lidar check and saves.
Sources: Street View Nov 2024. Pano tPdINucm0Jm4... is on the south side of Forbes opposite the door; I looked at
headings 347, 350 and 5 with fov 45-80, which covers the whole front, the storefront and the upper floor. Pano
W01zy8uCYTWl... is in front of 4615 Forbes; heading 300 shows the SE corner, the blade sign's east face and the Zebina
Way wall. Heights come from the 5.9 m front (about 80 px/m, eye about 2.4 m over the sidewalk): Z = sidewalk 2.92 +
px / 80, +-0.15 m. Nothing was saved or traced.

**Two changes to the massing, made in facades.py (massing.py itself is untouched):**
- **The Forbes face moves north by 0.44 m, from v -0.42 to v +0.02.** Oblique lidar returns on the front wall itself
  (Z 4-12.5) fall at v -0.13..+0.1 in every 0.5 m u-bin (median about -0.07). Only the parapet-top returns and the
  blade-sign returns reach -0.35..-0.55. The white panel skin goes on at OFF = 0.10 (plane v -0.08, on the measured
  wall), with the glazing recessed 8 cm behind it. Every massing vertex on the old front line moves, including
  M_Front, the parapets and M_PartyWall_WF. The shadow proxy follows.
- **M_Stack_1 is cut 0.24 m lower** so that the new rain cap (legs plus a 6 cm plate) tops out at the measured 9.70.
  Without the cut, p95 went from 0.49 to 0.73.

**South (Forbes), white aluminium-composite panels:**
- Panel joints: dark 22 mm strips, horizontal at Z 6.26, 7.60, 8.90, 10.80 and 11.85; vertical at u 0.78, 2.90 and
  5.18 (the photo).
- Piers: west u 0.10..0.78, carrying the red fire-department connection at +0.8 and a red alarm bell at +2.4; east
  u 5.18..6.00.
- Storefront u 0.80..5.18, dark aluminium:
  - a single glass door u 0.80..1.86 at the west end, with wide stiles, a bottom rail and a pull bar;
  - a 0.18 m post, then two big lights split at u 3.62 over a 0.2 m grey kick plate;
  - a transom bar at door head (sill + 2.30), with three transom lights above it up to the head (sidewalk + 2.94).
- Canopy: flat dark steel, u 0.55..5.40, projecting 1.1 m. The fascia runs Z 5.86..6.17 on three sides, with three
  soffit downlights.
- Transom ribbon: Z 6.36..7.11, u 0.80..5.20, 4 equal lights.
- Upper window: Z 8.90..10.80, u 0.85..5.30, 4 equal lights, heavier frames, sill flashings.
- **SIGN_1 (blade sign):**
  - a red box u 5.55..5.67, from 0.08 to 0.53 m out, Z 8.95..11.05, on two dark brackets with a dark base cap. The
    lidar returns are at u 5.4-5.7, v -0.39..-0.55, Z 8.7-10.5.
  - SIGN_1 itself is two single-sided panels (E and W faces) with the text `C\nH\nI\nP\nO\nT\nL\nE`. In reality
    CHIPOTLE runs rotated 90 degrees down the sign. The runtime (src/render/text.ts) draws upright lines only on a
    vertical panel, so the letters are stacked. They are white by default (HERO_DEFAULT), on the red panel.
- **SIGN_2 (medallion):** the round red medallion on the glass right of the door, drawn as a plain red 16-gon
  (r 0.44 m, centre u 2.89, Z sidewalk + 1.52) with its wording `CHIPOTLE\n^MEXICAN GRILL` as text. The logo artwork
  is not traced.
- No street number is legible, so none is modelled.
- Brick strip: MAT_BrickRed on the party-wall filler's Forbes face, between Pepper Space and our west pier, up to
  10.25. It matches the brick visible there in the photo.

**East (Zebina Way):**
- White panels for v up to 4.5, with the front's horizontal joints and a vertical joint at v 2.1.
- Dark ribbed siding behind that, with ribs at a 0.30 m pitch, on both blocks.
- A grey cabinet hung on the wall: lidar u 6.04..6.39, v 7.95..8.75, top 5.06; modelled Z 3.90..5.06.
- A small grey box near the front, at v 2.15..2.65, 0.45-1.05 m above grade (the photo).

**North / back wall / west:**
- North wall and the front block's back wall above the rear roof: dark ribbed siding. The ribs stop under M_WallBox.
- West: light panel on the front block above Pepper Space (Z 10.25..12.86); dark siding on the rear parapet above the
  filler (7.40..9.00).

**Roofs:**
- Grey metal copings (6 cm thick, 3 cm overhang) on both parapet rings.
- 0.25 m base flashing inside both roof wells.
- Louvre panels and fan grilles on the rooftop units (two fans on M_RTU_1), plus the stack's rain cap.

**Materials (8):** MAT_WhitePanel, MAT_MetalSidingDark, MAT_RoofMembraneDark, MAT_MetalGrey, MAT_GlassDark,
MAT_MullionDark, MAT_SignRed and MAT_BrickRed, all shared names and colours.

### Entrances

| entrance | faces | where (G) | sill | notes |
|---|---|---|---|---|
| Main door | Forbes Ave sidewalk (south) | u 0.80..1.86, v 0.00 (glass plane; skin face v -0.08) | Z 3.026 (REF_terrain + 0.02; sidewalk 2.96-3.00) | single glass door in a dark frame, transom over it, under the canopy; a grey metal threshold runs out to the skin face. The ground floor is at the sidewalk: no steps. |
| Service door | Zebina Way (east) | v 17.20..18.20, u 6.01 | Z 3.719 (REF_terrain + 0.02) | **not seen in any imagery.** A plain grey steel door with a lamp over it and a metal step. This is the likely kitchen door on the alley; low confidence. |

There is no rear (north) door. The rear ground is at 5.8 and the rear roof at 7.4-7.6, which leaves only about 1.6 m
of wall.

### Landscape hand-off

- Forbes Ave sidewalk in front of the storefront: a steel vault / areaway grate set in the sidewalk, about u 2.8..4.3,
  v -1.0..-1.5 (the photo).
- A wall-mounted bike-rack loop and a post at the west pier, about u -0.4..0.1, v -0.6.
- The utility pole with streetlight and the "no parking" sign on the Forbes curb in front of Pepper Space,
  u about -1.5, v -2.
- Zebina Way (the alley east of u 6.0): asphalt sloping up from 2.93 to 5.3; trash and recycling carts at the front
  of the alley, about u 6.3..7.2, v 0..2.
- The fence along the alley behind the building (lidar Z 7.0-7.1 at u 6.0-6.5, v 28..31).

### Lidar check after the facades

`node scripts/hero.mjs verify forbes_4611_chipotle --accept-iou "<reason above>"` reports ok:
- roof median |r| 0.05 m, p95 0.49 m, bias -0.031 m;
- iou_lidar_tolerant 0.513 (0.508 at massing) and iou_lidar 0.403;
- cells_model_only_beyond_1m 0, lidar-only cells 225 (all neighbours, as listed above);
- model_max_z 12.92 (the coping) against a DSM max of 12.98.

The only target missed is the IoU, which the waiver covers. `hero.mjs stats`:
- 2,202 triangles, 41 mesh objects, 8 materials;
- SHADOW 264 / 3000, COLLIDER 1,122 / 16000;
- SIGN_1 and SIGN_2 pass the sign check; ok.

Check renders (EEVEE, eye 1.6 m over REF_terrain, matched to the Street View spots):
- `renders/fac_front.png` and `fac_store.png` (pano tPdINucm0Jm4);
- `fac_se.png` (pano W01zy8uCYTWl);
- `fac_aerial.png` and `fac_rear.png`.

### Uncertainties

- Canopy depth (1.1 m) and fascia height come from the photo only. The lidar shows no returns on it.
- The blade sign's projection is 0.45 m (the lidar's outermost returns are 0.47 m off the measured wall). In reality
  its lettering is rotated; here it is stacked (see SIGN_1).
- East service door: assumed, not seen.
- The back wall and north wall siding come from Google 3D only.
