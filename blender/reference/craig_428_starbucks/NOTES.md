# Starbucks, 425 S Craig St / 4601 Forbes Ave (`craig_428_starbucks`, OSM way/1306720931): massing notes

The **south 11 m of the three-storey white-painted commercial block** at the **NE corner of S Craig St and Forbes Ave**.
Starbucks has the ground floor. OSM tags: `building=yes`, `amenity=cafe`, `brand=Starbucks`, `addr:housenumber=428`,
`addr:street=South Craig Street`. Street View labels the Craig front **425 S Craig St** and the Forbes front
**4601 Forbes Ave**. The real number on the Craig door is unconfirmed. **Not CMU: `cmu:false`.**

## The block and the split with craig_417

- Lidar and Google 3D show **one building** from Union Grill (N) to Forbes (S). It has one flat light-grey roof, one
  cornice, one parapet and one painted-brick-and-stone facade. OSM splits it into **craig_417** (way/172661493,
  Sushi Fuku / 417 / 419, modelled by another lane at the same time) and this Starbucks part.
- The lidar cannot place the split, because the roof runs through it with no step. **I use craig_417's line exactly:
  G v = -32.30** (`SPLIT`). That is the north face of the wide ground-floor pier where the STARBUCKS COFFEE fascia
  starts. craig_417 confirmed it in Street View: the pier spans v -32.29..-33.71.
- Our north face is at v -32.31, 1 cm inside craig_417, so the two models neither gap nor share a plane.
- **Shared with craig_417.** These match on purpose: the front line u 1.40, the cornice section (h 11.70..12.38,
  0.85 m projection), the west parapet (u 1.40..2.30, top h 13.24), the rear line u 16.05, the rear parapet top
  (h 12.47) and the roof height along the split (our roof surface equals 417's plane there). Only the rear parapet's
  inner face differs: 417 uses u 15.45, and I use u 15.15 because our returns start at u 14.95. That leaves a 0.30 m
  notch on the roof at the split, visible only from above.
- **East: Joseph Stern Building** (way/172661098, Hillel JUC, roof h 11.7-11.9 / Z ~17.2 here). There is a no-return
  slot at u 15.75..16.5 between the parapets, then Stern's roof. Stern's Forbes face is at v ~-43.3 with no
  projecting cornice. Our cornice stops against it at u ~16.
- **South: Forbes Ave sidewalk.** **West: S Craig St sidewalk.** There are street trees, utility poles, a traffic
  signal pole at the SW corner, and buses / trucks in the lidar, which show as dh ~2.9 cells on both streets.

## Frame

- Grid G is **the craig_407 / 411 / 413 / 417 grid**: origin O = (-266.0, -8.75), rotated 5.0 deg.
  u = dx cos + dy sin (+u = E, away from S Craig St); v = -dx sin + dy cos (+v = N). **h = Z - 5.44.**
- **The Forbes face is skewed in G**, at v = -42.65 - 0.049 u (2.8 deg). It is not square to S Craig St.
- Outline (G, CCW): SW (1.40, -42.72), SE (16.05, -43.44), NE (16.05, -32.31), NW (1.40, -32.31).
  Craig front 10.4 m, Forbes front 14.7 m.
- **World corners:** SW (-260.88, -51.18), SE (-246.23, -50.62), NE (-247.20, -39.54), NW (-261.79, -40.82).
- OSM's outline is ~1.6-1.9 m north and ~1.5 m west of the lidar building. The shift is the same as on 417, 420 and 418.
- **Ground.** The Forbes walk is Z 3.69 at the SW corner, falling east to 3.36 at the SE corner (1.5 m out from the
  face). The Craig walk is Z 4.10 at the split and 3.84 at the corner. The lowest ring cell is Z 3.37, so the
  **model base is Z 3.07**.

## Massing (src/massing.py, collection CRAIG_428_STARBUCKS_MASSING)

| Object | Extent (G) | Z | Notes |
|---|---|---|---|
| `M_Main` | outline above | base 3.07, roof surface | Walls go straight up to the membrane. The roof **rises toward Forbes**: h = 417(u, -32.3) + (v + 32.3)(-0.02063 - 0.0010 u), so Z 17.56 / 17.27 at the split (W / E) and 17.77 / 17.65 at the Forbes parapet. The top is a 2 x 2 quad grid. `MAT_PaintedMasonry` / `MAT_RoofMembraneLight` |
| `M_Cornice_W` | u 0.55..1.45, v Forbes face..split | **17.14 .. 17.82** | Top cornice on S Craig, 0.85 m projection, continuing 417's. `MAT_TrimWhite` |
| `M_Cornice_S` | 0.85 m south of the Forbes face to 0.05 m in, u 0.55..16.05 | 17.14 .. 17.82 | Top cornice on Forbes. Returns lie 0.84-0.91 m out from the face, p50 h 12.26-12.33. It runs under the west cornice to form the SW corner |
| `M_Parapet_W` | u 1.40..2.30, v (face + 0.85)..split | top **18.68** (h 13.24) | as 417 |
| `M_Parapet_S` | face..face + 0.90, u 1.40..16.05 | top **18.70** (h 13.26) | returns from the face to 0.68 m in (p95), top p50 13.26 / p90 13.34 |
| `M_Parapet_E` | u 15.15..16.05, v (face + 0.85)..split | top 17.91 (h 12.47) | rear parapet over Stern (tops p50 12.47, p90 12.54) |

**There are no rooftop units on this part.** The residual map (h - roof > 0.25 inside the parapets) has only
parapet returns, and the Google top-down shows bare light membrane. craig_417's units start north of the split.
**Triangles: 90** (shadow 72, collider 72). Materials: `MAT_PaintedMasonry` (0.80, 0.79, 0.76), `MAT_RoofMembraneLight`
(0.62, 0.62, 0.60) and `MAT_TrimWhite` (0.86, 0.85, 0.81, roughness 0.6). All three use the same names and values as
craig_417.

## Elevations (for the facade pass)

The facade continues craig_417's. **Read `blender/reference/craig_417/NOTES.md`, section Facades, and reuse its
sections** (pier rustication, leaded transom band, entablature, window trim, recessed panels, quoins, modillion
cornice) so the two halves read as one building. These floor levels are shared with 417:

- Storefront head band Z 7.40..7.55, leaded transoms Z 7.55..8.45, entablature fascia Z 8.45..9.45, ledge to Z 9.90.
- Floor 2 windows Z 10.10..12.15, floor 3 windows Z 13.65..15.90.
- Grey recessed panel under each floor-3 window, Z 12.85..13.40.
- Cornice soffit Z 17.14, cornice top Z 17.82, parapet top Z 18.68-18.70.

What I saw (Street View Nov 2024 from the south kerb of Forbes, and Sep 2026 from the west kerb of S Craig; Google 3D
obliques at headings 0, 45, 90 and 315, plus a top-down). All of it was reference only: nothing saved or traced.
Positions are rough. **Re-measure in Street View** the way craig_417 did (pixel solve with pitch).

- **South, Forbes Ave (4601 Forbes).** Three storeys.
  - *Ground floor:* cream stone rusticated piers carrying the entablature, with leaded / stained-glass transom lights
    over every bay. About four bays: a corner pier, then three Starbucks windows (the first two under the lettering),
    then an east bay with a louvred / blinded window. The east end has a narrow pier against Stern. **STARBUCKS
    COFFEE** is white letters on a dark fascia band on the entablature, over the west ~2/3 of the front.
    `SIGN_` text = `STARBUCKS COFFEE`.
  - *Floors 2 and 3:* **four windows per floor**, evenly spaced: dark-framed sash windows in light trim on stone
    sills, with a grey recessed panel under each floor-3 window. **Rusticated quoins at both corners** (SW and SE).
  - *Top:* the modillion cornice and the plain parapet.
  - On the sidewalk there are a utility pole, a signal pole, trash bins and two blue recycling dumpsters by the east
    bays. Those are landscape items, not building.
- **West, S Craig St (425 S Craig), v -32.30..-42.72.**
  - *Ground floor, from the split southward:* the wide pier at v -32.30..-33.71 (the STARBUCKS COFFEE fascia starts
    over it). Then **two large Starbucks windows** under leaded transoms. Then the **Starbucks entrance**, a single
    wood-framed (red-brown) glazed door with a transom, right by the SW corner pier, at about v -40.6..-41.7,
    world ~(-261.0, -49.5). Its sill is the walk, Z ~3.86 (+0.02), with no steps. Last comes the corner pier.
  - The fascia lettering runs over the windows and the door: `SIGN_` text = `STARBUCKS COFFEE`.
  - *Floors 2 and 3:* about **two windows per floor** (a pair over the Starbucks windows), with the same trim, sills and
    recessed panels as 417, and the SW corner quoins.
  - craig_417's black steel railing (u 0.25..1.40, v -30.95..-32.28) continues south past the split in Street View:
    continue it along the pier.
- **East (rear).** Only the parapet (~0.7 m above Stern's roof) and the coping show. Use a metal coping like 417's.
- **North.** Inside craig_417. Nothing to model.
- **Roof.** Light grey membrane. Add base flashing on the inside of the parapets. **No units.**
- **Sign style.** Starbucks lettering is white on dark green / black. A plain `SIGN_` panel with the real wording in
  real font glyphs is enough. **No traced siren logo.** The colours would need `data/signs.json`, which is a shared
  file. Leave it to the integrate step, or use the default style.

## Verify (hero.py verify, blender/reference/craig_428_starbucks/hero/verify.json)

- `roof_residual_median_abs` **0.064** (target 0.15) and `roof_residual_p95_abs` **0.132** (target 1.0). Bias is
  -0.064, over 60 cells compared. `cells_model_only_beyond_1m` **0**.
  - The model sits ~0.07-0.12 m under the 1 m max-surface DSM near the split, because the roof is pinned to 417's
    plane there. The free plane fits 0.07 m higher at the split. I kept the shared edge.
- `iou_lidar_tolerant` **0.555** (gate 0.95). **This needs a waiver at export.** The block continues on two sides
  inside the 6 m comparison ring.
  - `src/audit.py` (output `src/_audit.json`) sorts the 238 lidar-only cells outside the model outline + cornices:
    - **134 N**: craig_417's part of the block. The roof continues with no step; 84 of these cells are inside
      way/172661493.
    - **26 E**: the Joseph Stern Building, behind the rear wall.
    - **34 edge**: within 1 m of our cornices, the DSM smearing the cornice edge outward.
    - **44 S/W street**: buses / trucks on Forbes and Craig (dh ~2.9), the street tree at the corner (dh 6-12), and
      417's cornice smear on Craig.
  - Of the 29 cells inside our OSM outline, 23 are craig_417's part (OSM's split is 1.9 m north of the real one),
    5 are cornice smear and 1 is the corner tree.
  - **None is part of this building**, and there are 0 model-only cells, so the masked IoU is 1.0.
- Suggested waiver: `--accept-iou "lidar-only cells are all neighbours: the same block's craig_417 part continues the roof north with no step (way/172661493), the Joseph Stern Building way/172661098, cornice-edge DSM smear, and Forbes / S Craig buses and street trees (src/_audit.json); 0 model-only cells"`.

## Uncertainties

- **The split (v -32.30)** comes from craig_417 (facade evidence), not the lidar. If 417 moves `SPLIT`, change
  `SPLIT` here (one constant).
- The rear wall line u 16.05 sits inside the no-return slot (u 15.75..16.5). Its real position is ±0.4 m.
- The ground-floor bay positions on both fronts, the exact Starbucks door position, and whether Forbes has an
  upper-floor door at its east bay (4601 Forbes). All need re-measuring.
- No architect or date found. It reads as an early-20th-century commercial block, like 417.

## Scripts

- `src/prof.py [u0 u1 v0 v1 cell]`: writes `src/_pts.npy` (the points in G) and prints a max-height map.
- `src/scan.py u|v lo hi a0 a1 step`: strip scans in G.
- `src/massing.py`: builds `CRAIG_428_STARBUCKS_MASSING`, runs the lidar check and saves the blend.
- `src/audit.py`: the lidar-only cell audit, written to `src/_audit.json`.

## Facades (src/facades.py)

Re-runnable. It re-runs massing.py (no verify, no save), rebuilds every child collection of CRAIG_428_STARBUCKS except
the massing (`FACADE_W`, `FACADE_S`, `ROOFS`, `TRIM_DETAIL`, `SIGN_DETAIL`), writes box UVs, runs the lidar check and
saves. Backup of the pre-facade .blend: `src/_pre_facades.blend.bak`. `src/render_ctx.py` renders a view with
craig_417 appended in memory (never saved) and takes eye / target in grid G (`g:u,v,dz`).

It reuses craig_417's sections and constants so the two halves read as one building: the rusticated stone piers
(0.30 proud, 0.36 m courses, plinth), the stone head band 7.40..7.55, the leaded transom band 7.55..8.45, the
entablature (fascia 8.45..9.45 with bead, step, ledge to 9.90 at w 0.53 = lidar u 0.87), the painted-brick skin 0.12 m
proud from 9.90 to the cornice soffit 17.14, upper windows at Z 10.10..12.15 and 13.65..15.90 in light trim on stone
sills, grey recessed panels (12.85..13.40) under the 3rd-floor windows, rusticated quoins, and the bed moulding /
modillion / corona / crown-lip cornice detail. Same material names and values as 417 (10 materials).

**Sources.** Google Street View, reference only (nothing saved or traced), one render-lock session:
- Forbes pano `-J9wPAfC0...` (Nov 2024), south side of Forbes Ave. Resected at G (3.42, -53.90) from the SW pier corner
  and the SE end (it is 2.3 m south of its lat/lon, like the OSM shift). Two pitch-0 views, vertical fov 60
  (f = 601.9 px on the 695 px screenshot), headings 355 and 35. Every bay edge and window edge seen in both views
  agrees to <= 0.07 m, so the Forbes positions are good to ~0.1 m. Heights from the same views (camera Z ~6.1)
  put the window head at 7.25 and the transom band at 7.6..8.6, matching 417's levels.
- Craig pano `uVCRK_Pw...` (Sep 2026), west kerb of S Craig, about G (-7.9, -39.3). Headings 85 (pitch 0 and 30)
  and 40. The resection is weaker (no frontal pair of known edges; the solutions spread ~0.4 m), so the Craig
  positions are +-0.3 m.

**Corrections to the massing notes.**
- **craig_417's black railing does not continue south.** In the Sep 2026 pano (headings 40 and 85) it ends at the
  north face of the wide pier, at the split. Nothing is added on this side.
- The Craig front has **two Starbucks windows, a narrow dark window and the door**, not two windows and the door.
- The Craig upper floors have a **pair** of windows per floor over the Starbucks windows, with blank wall between
  them and 417's last window, as the massing notes guessed.
- The upper windows are 2 lights wide by 3 high (centre mullion, two bars), on both fronts.

**WEST, the S Craig St front (425 S Craig).** s = -32.31 - v. From the split, south:
- the wide pier v -32.30..-33.80 (417 measured its north face at -32.29). Its rustication starts on 417's course line
  (walk Z 4.12 at 417's last pier), so the courses run through the split;
- **Starbucks window 1** v -33.80..-36.05, a stone mullion post to -36.30, **window 2** to -38.35: dark-framed glass
  Z 4.80..6.75 on a cream stone bulkhead, a stone band 6.75..7.40 over the glass;
- pier v -38.35..-39.55;
- a **narrow dark window** v -39.55..-40.25 (posters behind the glass), a slim post;
- the **Starbucks door** v -40.35..-41.45 (see Entrances);
- the SW corner pier v -41.45 to the corner, wrapping 0.30 m onto Forbes.
- Leaded transoms over windows 1+2 and over the narrow window + door. The entablature runs the whole front and
  wraps the corner. `SIGN_1` "STARBUCKS COFFEE" is a dark band (0.10 m proud of the fascia) at v -32.90..-41.40,
  Z 8.92..9.58: white letters on a dark band in the pano, high on the fascia right under the ledge.
- Floors 2 and 3: windows at v -35.25..-37.25 and -38.20..-40.20. SW corner quoins (0.95 / 0.70 m blocks)
  that wrap onto Forbes, alternating long / short with the Forbes face.
- Cornice detail continuing 417's.
- The W skin, entablature, cornice detail and split pier start 1 mm short of 417's end faces at v -32.30, so
  there is no visible seam. Our massing north face stays at -32.31.

**SOUTH, the Forbes Ave front (4601 Forbes).** Skewed 2.8 deg, s from the SW corner (s ~ u - 1.40):
- piers at u 1.40..2.16 (corner), 3.90..4.86, 7.28..9.00 (wide, sign pole in front), 11.79..12.65, and 14.50..16.05
  (east end, against the Joseph Stern Building);
- four bays between them: u 2.16..3.90 (single light), 4.86..7.28 (centre mullion, the "your favorites" window),
  9.00..11.79 (centre mullion, blinds) and 12.65..14.50 (single light, blinds). The glass is Z 5.10..7.25 over tall
  cream bulkheads, because the walk falls east from 3.69 to 3.36. All four have leaded transoms.
- `SIGN_2` "STARBUCKS COFFEE": a dark band at u 2.31..10.62, Z 8.92..9.58. The east third of the fascia is plain.
- Floors 2 and 3: four windows per floor at u 2.72..4.61, 5.61..7.35, 9.21..11.10 and 12.28..14.23, with grey
  panels under the 3rd-floor row. Quoins at the SW (wrapping) and SE corners.
- The cornice detail runs from the corner (it overlaps the W cornice there) to the Stern end. There is no 4601
  upper-floor door on Forbes in the pano, so all four bays are shop windows.

**NORTH.** Inside craig_417. Nothing to model.

**EAST (rear).** Only the parapet shows over Stern: a metal coping (Z 17.91..17.96).

**ROOFS.** Stone copings on the Forbes and Craig parapets (the Craig one stops 5 mm short of our north face, to meet
417's). The rear coping is metal. Base flashing (0.15 m wide, 0.30 m up) runs along the inside of all three
parapets. **No rooftop units.**

**Entrances** (the sill is REF_terrain at the doorway + 0.02):

| Door | Where | World (door face) | Sill Z | Notes |
|---|---|---|---|---|
| Starbucks (main, only public door) | S Craig St, v -40.35..-41.45, just north of the SW corner pier | (-261.08, -49.38) | 3.957 | single leaf, red-brown wood frame (`MAT_DoorOak`), tall glass panel, kick panel, pull bar, glass transom 6.75..7.40, leaded transom over; recessed 0.26 m behind the pier faces; flush stone threshold (no steps; the walk is 3.84 at the corner and 3.94 at the door) |

No door on Forbes (four shop windows). The upper floors are reached through 417's oak doors at 417 S Craig.

**Landscape hand-off** (not modelled; on the sidewalks):
- Forbes: a utility pole near the SW corner kerb, the traffic signal / pedestrian-signal pole at the SW corner,
  a sign pole in front of the wide pier at u ~8, trash bins and two blue recycling dumpsters in front of the
  east bays (u 10..16), and pallets stacked against the bulkheads in Nov 2024.
- Craig: a wooden utility pole and the crossing-signal pole near the corner (world ~(-263.5, -48.5)), a planter
  with flowers and a no-parking sign at the split pier, a trash can.
- The curb ramp / tactile pad at the corner.

**Hand-offs for integrate / other lanes.**
- `data/signs.json` (shared): `SIGN_1`, `SIGN_2` white sans letters (Starbucks uses a white serif-less wordmark)
  on a dark green-black band, e.g. letters `#ffffff` on `#1e2a24`. No siren logo.
- **craig_417:** its roof flashing along its south edge (`F_Roofs`, along v -32.30 from u 2.30 to 15.45, 0.30 m up)
  now stands as a curb across the shared roof, visible in aerials. With this hero in place it could go. Also, its
  NOTES say the railing continues south past the split, but the Sep 2026 pano shows it ends at the split.
- The 0.30 m notch on the roof at the rear parapet (417 inner face u 15.45, ours u 15.15) is still there.
- Land craig_417 and craig_428_starbucks together, and hide way/1306720931's procedural box with this hero.

**Not modelled / low confidence.**
- The Craig bay positions are +-0.3 m.
- The leaded glass is one flat material: the green garland / Starbucks pattern in the transoms is not drawn.
- Window decals, the wall lamps by the door and on the 417 pier, and the interior are not modelled.
- The pier rustication courses at the SW corner step 2.5 cm where the two fronts meet (setback courses).

**Triangles: 3,922** (massing 90, FACADE_W 748, FACADE_S 1,348, TRIM_DETAIL 1,668, ROOFS 48, SIGN_DETAIL 20).
Collider 2,174, shadow 72. 10 materials. `hero.mjs stats` passes.

**Verify after the facades** (unchanged): `iou_lidar_tolerant` 0.5553 (it still needs the waiver above),
`roof_residual_median_abs` 0.064, p95 0.132, `cells_model_only_beyond_1m` 0, model_max_z 18.76 (dsm max 18.75).

Renders (WORKBENCH, renders/): `fac_forbes.png` (the Forbes pano spot), `fac_craig.png` (the Craig pano spot, with
417), `fac_corner.png` (from across the intersection), `fac_door.png`, `fac_split.png` (with 417), `fac_aerial.png`.
