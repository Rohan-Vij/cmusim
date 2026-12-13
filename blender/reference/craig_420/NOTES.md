# 420 South Craig Street, Chase Bank (`craig_420`, OSM way/853372508): massing notes

The **Chase Bank branch at the NW corner of Forbes Ave and S Craig St**. It is private, **not CMU** (`cmu:false`).
OSM tags: `building=yes`, `addr:housenumber=420`, `addr:street=South Craig Street`. Google lists "Ellen Freeman
Immigration Law" in the upper floors. Street View (Sep 2026) shows the CHASE signs and an ATM vestibule at the corner.

The building has **three parts with two alignments**:

1. **The old house:** a Second Empire brick house, **square to Forbes Ave** (grid H). Two tall red-brick storeys rise
   to a bracketed cornice. Above them is a steep **slate mansard** third storey with arched dormers. A low-hipped deck
   sits on top, with a raised hipped **pavilion** at the SW corner and **red brick chimneys** on the Craig face (S end)
   and on the N edge.
2. **The corner block:** a two-storey, **pale grey painted** block at Forbes / S Craig with a flat roof and parapet.
   It carries the CHASE signs on both street faces, and the ATM / entrance is at the corner. Its W, N and S sides are
   square to Forbes, and its **E face follows S Craig St**.
3. **The front addition:** a **one-storey white-panelled** addition that fills the wedge between the old house and S
   Craig St. It has the "420" glass door, storefront glazing, and a white fascia band over a dark sign / canopy strip.

I found no architect, date or drawing. The house reads as 1870s-1890s Oakland Second Empire, and the corner block
and front addition are 20th-century bank alterations.

Neighbours (ref.json, Google 3D, Street View):

- **North: Subway**, `craig_418` (way/272917029), a one-storey storefront with roof h ~4.5-5.1. Its lane modelled its
  S wall on G v = 0. The old house is square to Forbes, so its N wall (H b = -0.35) runs from G v -0.4 at the W end to
  **G v +2.5 at the NE corner**. The lidar cornice line (h 9.5-9.6) is straight across here, so the old house really
  does reach over that line. A triangle of the Subway massing (up to 2.8 m deep at u ~9.5) is inside our main block,
  where it is hidden. The front addition stops at G v = 0, Subway's S wall, which is also where the brick pier stands
  in Street View.
- **West: Forbes-Craig Apartments** (way/810153981), seven storeys, h ~17. It is square to Forbes, and its E wall is at
  H a -1.0, with a **0.6-0.7 m open gap** to our W wall (no returns at a -0.75). Keep the gap open.
- **South: Forbes Ave** sidewalk (DEM Z 3.80-3.88), with a street tree in front of the Apartments (h 7-10 at
  H b -24..-26.5).
- **East: S Craig St** sidewalk. The DEM is Z 4.44 at the Subway line, falling to 4.16 at G v -12 and 3.90 at the
  corner. Street trees, a lamp post and a planter are street furniture.

Sources: the lidar (USGS 3DEP 2024 QL1, in ref.json). Google Maps 3D obliques at headings 0, 45, 90, 135, 180, 225,
270 and 315, plus top-down. Street View Sep 2026 from the SE corner of the intersection (heading 310) and from the E
kerb in front of 420 (heading 240).

## Frames

All three grids share the origin O = (-294.912, -36.072), the OSM NW node, which is also craig_418's SW corner.

- **G** (craig_418's grid): rotated 1.1 deg. u = east, v = north.
- **H** (square to Forbes): rotated **18.5 deg**. a = along Forbes (+a ~ ENE, toward Craig), b = perpendicular
  (+b ~ NNW, toward Subway). `H(a, b)` and `to_H(x, y)` are in `src/massing.py`.
- Heights: **h = Z - 4.67** (the ref.json median ground). The sidewalks are lower: Craig Z 3.9-4.44, Forbes Z 3.8-3.9.
- The lidar puts the street faces **~1.4 m E (Craig) and ~1.8 m S (Forbes) of OSM**. craig_418 found the same 1.1 m
  shift at the Craig front.

## Massing (src/massing.py, collection CRAIG_420_MASSING)

World outlines, CCW:

- **MAIN** (old house walls, H a -0.30..9.55, b -17.00..-0.35): (-289.80, -52.29) (-280.46, -49.16)
  (-285.74, -33.37) (-295.09, -36.50).
- **CB** (corner block): SW (-287.79, -58.31), SE (-278.24, -55.11), NE (-278.78, -48.60), NW (-289.80, -52.29).
  In H, the S face is at b -23.35, the N face at b -17.00 (shared with MAIN's S wall) and the W face at a -0.30. The E
  face is G u = 15.05 - 0.065 v.
- **ADD** (front addition): SW (-280.46, -49.16) (MAIN SE corner), SE (-279.39, -48.80), NE (-280.61, -35.80)
  (on G v = 0), NW (-284.91, -35.88) (MAIN E wall at G v = 0). Its street face is G u = 14.30 - 0.075 v.

Base Z **3.50** (lowest ring cell 3.80 at the Forbes sidewalk, minus 0.3).

| Object | Extent | Z (h) | Notes |
|---|---|---|---|
| `M_Main` | MAIN | 3.50 to 13.92 | brick walls, buried 0.05 under the cornice |
| `M_Cornice` | H a -0.55..9.80, b -17.0..-0.10 | 13.87 to **14.17** (h 9.20-9.50) | the cornice slab, 0.25 m proud on W, E and N. Lidar cornice returns are h 9.3 (W) and 9.5-9.6 (N, E) |
| `M_Mansard` | wall line at h 9.45 up to the deck a 0.0..9.0, b -16.4..-1.0 | deck edge **17.22** (h 12.55), ridge **17.72** (h 13.05) | slate slopes (rise 3.1 m over a 0.3-0.65 m inset, so ~80 deg) and a membrane hip deck. The ridge runs along b at a 4.5, b -5.5..-11.9. Deck returns are 12.55-12.65 at the edges and 12.95-13.1 in the middle |
| `M_Pavilion` | H a 0.35..3.10, b -16.60..-13.85 | eaves **18.97** (h 14.30), apex **19.42** (h 14.75) | raised SW pavilion (154 returns, p50 14.34, p90 14.64). Its S face comes down the mansard. In Google 3D it is a dark slate hipped box with a white arched dormer facing S |
| `M_Chimney_E` | H a 8.35..9.05, b -15.00..-13.15 | top **18.12** (h 13.45) | the red brick chimney at the S end of the Craig face (Street View). Its top is set back on the mansard |
| `M_Chimney_N` | H a 6.10..7.35, b -1.50..-0.95 | top 18.14 (h 13.47) | two flues (lidar clusters at a 6.1-6.6 and 7.0-7.3) |
| `M_Corner` | CB | 3.50 to 14.00 (h 9.33) | grey walls and the base roof |
| `M_CornerRoof_S` | H a -0.3..6.5, b -23.35..-19.6 | top 14.25 (h 9.58) | 0.25 m roof step (lidar 9.56-9.60 against 9.22-9.40 N of b -19.6) |
| `M_CornerRoof_E` | a > 6.5 up to the Craig face | top 14.39 (h 9.72) | lidar 9.68-9.76 |
| `M_ParapetForbes` | 0.3 m strip along the S face | top **14.57** (h 9.90) | lidar 9.8-9.95 |
| `M_ParapetCraig` | 0.3 m strip along the E face | top 14.55 (h 9.88) | |
| `M_RTU_1` | H a 5.94..7.89, b -21.58..-19.99 | top 15.47 (h 10.80) | 52 returns |
| `M_Addition` | ADD | 3.50 to the roof plane | roof plane h = 6.683 - 0.1523 a + 0.0346 b (H; 236 returns, median abs res 0.036). It falls from Z ~9.6-9.8 at the old house to ~9.3 behind the fascia |
| `M_AddFascia` | 0.8 m band behind the Craig face, G v -0.02 to H b -17.0 | top **10.09** (h 5.42) | lidar fascia band p50 5.42, p90 5.48 |

Triangles: **174** (shadow 174, collider 174). Materials: `MAT_Brick`, `MAT_Slate` (shared value 0.33/0.35/0.37),
`MAT_RoofMembraneDark`, `MAT_StuccoGrey` (new: corner block), `MAT_WhitePanel` (shared value), `MAT_MetalGrey`.

## Elevations (for the facade pass)

Floor heights come from the lidar and Street View. Measured from the Craig sidewalk (Z ~4.2), the old house cornice
top (Z 14.17) is ~10 m up, which makes **two ~4.7-5 m storeys**. The ground floor stands a little above the sidewalk
and is mostly hidden by the addition. The corner block parapet (Z 14.55) is ~10.5 m above the Forbes sidewalk (3.85),
also two storeys. The addition fascia top (Z 10.09) is ~5.7 m above the Craig sidewalk.

- **Old house, E face (S Craig St, behind the addition).** Red brick. **Second floor:** about six tall
  segmental-arched windows with light hoods (Street View 240), evenly spaced. Their heads sit about 1 m below the
  cornice, at roughly Z 13; take the exact module from a fresh Street View look. The **ground
  floor** of this face is hidden behind the addition, so only the second floor and above show. Above it is a
  **bracketed cornice** (dark painted) at Z 13.9-14.2. The **mansard** (Z 14.2-17.2) carries four dormers. From S to N: a
  **round-arched dormer**, a **gabled dormer** with a pointed pediment (a small arched window in it), then two more
  round-arched dormers. All have white surrounds. The **red chimney**
  rises between the corner block and
  the first dormer.
- **Old house, N face (over Subway).** Brick above the Subway roof (Z ~9.5) up to the cornice, with arched dormers in
  the mansard (Google 3D 225 / 180) and the N chimney.
- **Old house, W face.** Plain brick facing the 0.6 m gap to the Apartments. It is barely visible: a few windows at
  most. Keep it plain.
- **Old house, S face.** It rises above the corner block roof (Z 14.0-14.4) as the mansard only. The SW pavilion's S
  face has a **white round-arched dormer** (Google 3D 0 / 315). Smaller dormers sit at H a 5.0-7.3 (lidar returns
  at h 11.4-12.2 on the S slope).
- **Corner block, S face (Forbes) and E face (S Craig).** Pale grey smooth render with a plain coping parapet. Upper
  floor: tall rectangular windows (on Forbes, two big windows plus narrow ones). Ground floor: large multi-pane
  storefront windows (grid of small square lights, Street View) in grey frames, and a **corner entrance / ATM
  vestibule** behind a column at the SE corner. Two signs, `SIGN_1` on the Forbes face and `SIGN_2` on the Craig face,
  in the upper half of the second storey: `text` = `CHASE` (**dark blue** letters and the blue octagon logo on the
  grey render, Street View Nov 2024; corrected after review, it is not white). A small address sign on the Craig face reads "Ellen Freeman..." (not legible: use a `(...)` note if
  modelled).
- **Front addition, E face (S Craig St, ~13 m).** A white / light grey panel fascia band (~1.6 m tall, up to Z 10.09)
  over a thin dark band. Below that is full-height storefront glazing in grey frames (multi-pane), the glass entry
  door marked **"420"** in the N half (G v ~-3..-4), and a blue banner. At the S end the addition meets the corner
  block, which stands ~0.9 m prouder. The lidar sees a strip at h ~3.66 projecting ~0.25 m in front of the fascia: a
  sign band / canopy.
- **Roofs.** Dark membrane on the corner block, the addition and the mansard deck. Grey slate on the mansard slopes
  and the pavilion. One grey rooftop unit on the corner block, and small vents (Google top-down, not in the lidar).

## Verify (hero.py verify, blender/reference/craig_420/hero/verify.json)

- `roof_residual_median_abs` **0.031** (target 0.15), `roof_residual_p95_abs` **0.26** (target 1.0), bias -0.029,
  58 cells compared, `cells_model_only_beyond_1m` **0**.
- `iou_lidar_tolerant` **0.605**, below the 0.95 gate, so this needs a waiver at export. `src/audit.py` (output
  `src/_audit.json`) classifies the 318 lidar-only cells within 6 m of the outline. 74 belong to the Forbes-Craig
  Apartments (way/810153981, h 17, 0.6 m W of our wall). 71 belong to Subway (way/272917029). 163 have no outline
  (the Craig and Forbes street trees, and the big tree at Subway's SW). Only **10 are inside the OSM outline**, and
  all of them are DSM cells straddling the 0.6-0.7 m gap between our W wall and the Apartments (a 17 m wall next to a
  14 m cornice smears across 1 m cells). The footprint is only ~220 m², so the 6 m ring dominates the union.
  Suggested waiver text: `--accept-iou "lidar-only cells are the neighbours: Forbes-Craig Apartments way/810153981 (0.6 m W gap), Subway way/272917029, and street trees (src/_audit.json); the 10 cells inside OSM are DSM smear across the 0.6 m gap to the Apartments; 0 model-only cells"`.

## Uncertainties

- The ground-floor line and window module of the old house E face, which the addition hides.
- The exact dormer count and placement on the N and S slopes (Google 3D is soft). Check Street View from Forbes,
  heading ~0, before modelling them.
- The corner block's exact height split between floors (no floor line in the lidar). Street View suggests a ground
  floor of ~5 m and an upper floor of ~4.5 m, plus the parapet.
- The canopy / sign strip at h 3.66 along the addition front: its depth and material.
- Whether the old house N wall really reaches G v +2.5 at street level, or only the cornice does. The lidar cannot
  see under the cornice. The facade pass keeps the walls on MAIN.

## Scripts

- `src/prof.py`: points in grid G to `_pts.npy`, plus a 1 m height map.
- `src/profH.py`: points in grid H to `_ptsH.npy`, plus a 0.5 m height map.
- `src/scan.py` (G) and `src/scanH.py` (H): strip scans.
- `src/rtu.py`: rooftop-object clusters above the deck and the corner-block roof.
- `src/audit.py`: the lidar-only cell audit (to `_audit.json`).
- `src/massing.py`: builds CRAIG_420_MASSING, runs the lidar check and saves.

## Facades (src/facades.py)

`src/facades.py` can be re-run. It re-execs `massing.py` (no verify, no save), edits the massing (below), rebuilds
every other child collection of `CRAIG_420` (`_FACADE_E`, `_FACADE_S`, `_FACADE_N`, `_FACADE_W`, `_ROOFS`,
`_TRIM_DETAIL`, `_SIGN_DETAIL`), adds box UVs, runs the lidar check and saves. The pre-pass file is
`src/_pre_facades.blend.bak`.

- **Triangles: 3388.** Shadow 190, collider 2338 (`hero.mjs stats` ok).
- **13 materials.** From massing: `MAT_Brick`, `MAT_Slate`, `MAT_RoofMembraneDark`, `MAT_StuccoGrey`, `MAT_WhitePanel`,
  `MAT_MetalGrey`. Added, all shared names and values: `MAT_GlassDark`, `MAT_GlassLight` (the big upper windows of the
  corner block, which read white behind blinds in every pano), `MAT_TrimWhite`, `MAT_TrimDark`, `MAT_MullionSilver`,
  `MAT_CastStone` and `MAT_Concrete`.
- **Signs:** `SIGN_1` / `SIGN_2` "CHASE" are stucco-coloured panels on the Forbes and Craig faces. The real letters are
  **dark blue** (Street View Nov 2024), so they need a `data/signs.json` style (integrate step, see REVIEW.md "Fixes after
  review"); without one the runtime draws its default near-white letters, which barely read on the grey render. `SIGN_4` "4551" is on the awning valance. `SIGN_6` "420" is on the door transom.
  `SIGN_3` (the white "ELLEN FREEMAN / IMMIGRATION LAW" panel on the Craig face) and `SIGN_5` (the tenant plaque by
  the 4551 door) are `(...)` notes: the panels are white, so the default white letters would vanish, and
  data/signs.json is a shared file. The integrate step could add a style there (dark blue letters on `SIGN_3`). Chase's
  blue octagon logo is not modelled, since a logo can't be faked with boxes.

### Evidence
All Street View, Sep 2026 (reference only, nothing saved):
- **SE corner of Forbes / S Craig**, heading 310: both street faces of the corner block, the square corner pier, the
  gridded ground-floor windows, the belt course, the CHASE signs, the projecting top cornice, and the old house behind.
- **4551 Forbes pano** (camera W (-278.14, -64.23)), headings 10 and 335, almost square to the Forbes face. Positions
  along the face come from a camera fit on the two corners (f 284 px). Heights are scaled between the sidewalk (3.85)
  and the lidar parapet (14.57), so they are good to about +/-0.2 m.
- **420 S Craig pano** (camera W (-269.94, -38.01)), heading 255, almost square to the old house. It shows six arched
  windows, the cross gable, three dormers, the chimney, the cornice and downpipes, and the addition storefront.
  Positions come from two camera fits (anchors: the chimney, the N end of the old house, the two ends of the addition)
  and agree to about +/-0.5 m. Heights come from a pitch / eye-height fit on the cornice top and the fascia top.
- **411 S Craig pano**, heading 220: the old house N face is behind the street tree.
- Renders `renders/fac_se.png`, `fac_forbes.png` and `fac_craig.png` are taken from the three pano positions (eye 1.6 m
  above the sidewalk). `fac_ne_high.png` is an overview.

### Massing edits (made in facades.py; massing.py is unchanged)
- `M_Corner` has a **0.60 m deep notch at H a 0.62..1.81** on the Forbes face for the recessed 4551 door. A stucco
  lintel (`F_CornerS_skin`) closes it from Z 6.60 up to the roof. The footprint change is 0.7 m^2, and the verify
  numbers did not change (iou_osm 0.761 to 0.751).
- `M_Cornice` (the old house cornice slab) is repainted **`MAT_TrimDark`**. It is dark brown in Street View, not brick.

### As built
**Old house** (grid H; E face s = b + 17.0):
- **E face, above the addition roof:** six **segmental-arched 2-over-2 sash windows** at b -15.6, -12.4, -10.1, -7.9,
  -4.9 and -2.3. They are 0.95 m wide, with the sill at Z 10.90, the springline at 12.55 and the arch top at 12.90.
  Each has a white sash frame, a white stone sill, and a **white arched hood moulding with drop ears**. Two dark
  **downpipes** at b -13.6 and -6.7 run from the cornice to the addition roof.
- **Cornice:** a dark frieze (Z 13.60..13.87) and **brackets every ~1.2 m** under the slab, on the E, N and W faces.
- **Mansard, E slope:** a **brick cross gable** centred at b -8.9. Its base is 4.4 m wide on the cornice and its apex is
  at Z 16.97. It has slate rake roofs with white rake boards and a small arched window (Z 14.65..16.15). There are
  three **round-arched dormers** at b -12.0, -5.4 and -2.7: 1.1 m wide, Z 14.17..16.50, with white fronts and hoods,
  slate cheeks and tops, and arched sashes.
- **E chimney street stack:** a brick stack at a 9.05..9.45, b -15.00..-13.15, from the cornice up to 17.55, with a
  corbelled cap and **two rows of two arched panels**. Street View shows it rising in front of the mansard. The lidar
  cluster (a 8.38..8.99, Z 18.12) is the set-back top that massing.py already models. Both chimneys got corbelled
  caps.
- **N slope:** two dormers at a 2.4 and 4.6. **S slope:** one dormer at a 6.1, over the corner block roof (the lidar
  returns at h 11.4-12.2). **SW pavilion:** a white arched window surround on its S face (Z 16.25..18.45).
- A thin dark curb band runs along the mansard deck edge.
- The N and W walls are plain brick (N: hidden behind the tree; W: the 0.6 m gap to the Apartments).

**Corner block** (Forbes face s = a + 0.30; Craig face v -19.36..-12.84):
- **Ground floor:** stucco piers, a light cast-stone stall riser (to Z 5.00), and gridded windows with white muntins,
  Z 5.12..7.94. On Forbes: a 4 x 4 window at a 5.23..8.18 and a 2 x 4 at 8.42..9.44. On Craig: a 2 x 4 at
  v -19.00..-17.60 and a 4 x 4 at -17.20..-13.90. The Forbes face also has the **grey metal-panel infill** at
  a 2.60..5.16 with a high dark window (Z 6.95..7.85).
- **Belt course** Z 8.36..8.79. **Upper windows** Z 10.90..12.74: on Forbes, narrow at a 2.17..3.07, a big two-light
  at 3.87..6.52 and narrow at 7.32..8.22; on Craig, narrow at v -18.78..-17.93, big at -17.43..-14.78 and narrow at
  -14.28..-13.43. They have stucco surrounds and sills.
- **Top cornice** (frieze, bed and corona, proud 0.04 / 0.12 / 0.22) along Forbes, Craig and the short N return. The
  projection is kept small because the lidar face lines are taken at cornice height.

**Front addition** (S Craig face, v -13.03..0):
- White piers at v -13.03..-12.51, -7.30..-6.47 and -0.72..0, with low concrete bases.
- **Silver-framed storefront glazing** (Z base+0.35 to 7.75, transom bar at 7.05): 5 columns at v -12.51..-7.30,
  4 columns at -6.47..-2.64, and 1 column at -1.52..-0.72.
- The **"420" glass door** at v -2.64..-1.52, with a transom above it.
- A **projecting light band** at Z 7.75..8.35, 0.25 m proud: this is the lidar strip at h ~3.66.
- The **white panel fascia**, with 10 panel joints and a silver coping, up to 10.09.

### Entrances
| Door | Faces | World (x, y) | Sill Z | Notes |
|---|---|---|---|---|
| **"420" door, the Chase branch entrance** | S Craig St sidewalk (E) | (-280.42, -37.87) | 4.50 | single glass leaf, v -2.64..-1.52 on the addition face, at grade (sidewalk 4.41-4.43 at 0.8 m out). The threshold is a 4 cm lip |
| **"4551 Forbes" office door** (upper floors) | Forbes Ave sidewalk (S) | (-286.54, -57.26) | 4.12 | glass door in a 0.60 m deep recess (H a 0.62..1.81), concrete recess floor at grade, dark awning (Z 7.94 to 7.25, 0.9 m out) with "4551" on the valance |

There are no steps: both doors are at sidewalk grade, and the recess floor and thresholds are in the collider. No ATM
vestibule or corner door was seen. The corner is a solid pier with windows on both sides, so the "corner entrance"
in the massing notes is wrong. No rear or loading door is visible (the W gap and the N side are blocked).

### Landscape hand-off (not modelled)
- The traffic-signal / street-light pole at the SE corner, about W (-277.5, -56.5), with the S Craig St and Forbes Ave
  street signs, plus the yellow tactile curb ramp at the corner.
- A grey round planter with flowers by the Craig kerb in front of the corner block, about W (-276.8, -51.5). A
  cast-iron lamp post with a hanging flower basket and a "LAND OAK" style banner, about W (-277.3, -46.5).
- A black litter bin on Forbes in front of the 4x4 window, about W (-283.5, -60.0), and a bike rack W of the 4551
  door, about W (-289.5, -59.5).
- The street tree in front of the Forbes-Craig Apartments (h 7-10 at H b -24..-26.5) and the S Craig street trees.

### Corrections to the massing notes
- **There is no corner entrance or ATM vestibule.** The SE corner is a square stucco pier. The bank entrance is the
  "420" door in the addition, and the office entrance is the 4551 Forbes door.
- **The E chimney rises from the cornice** in front of the mansard (Street View). Only its top is set back, as massing
  models it.
- The E dormers sit at b -12.0, -5.4 and -2.7, with the cross gable at -8.9. From S to N: dormer, gable, dormer,
  dormer, as the notes said.

### Lidar check (hero/verify.json after this pass)
| Metric | Massing | Facades | Target |
|---|---|---|---|
| `roof_residual_median_abs` | 0.031 | **0.031** | <= 0.15, met |
| `roof_residual_p95_abs` | 0.26 | **0.26** | <= 1.0, met |
| `cells_model_only_beyond_1m` | 0 | **0** | 0, met |
| `iou_lidar_tolerant` | 0.6049 | **0.6049** | gate 0.95: waiver needed at export (see Verify above) |

### Open questions (facades)
- Window positions along the old house E face are good to about +/-0.5 m: the two camera fits disagree by up to
  1 m at the S end. The trio under the gable reads offset from the gable centre in both fits, and it is kept that way.
- The N face second floor may have windows (the tree hides it). It is left plain. The N dormer positions (a 2.4, 4.6)
  come from the Google 3D notes, not from a clear view.
- Is the E chimney's front stack (top 17.55) really lower than the lidar top (18.12, set back)? Street View fits put
  the visible top at ~17.56.
- `SIGN_3` and `SIGN_5` need a dark letter style in data/signs.json to be drawn (shared file, integrate step).

## Integration (2026-12-13)

- `data/signs.json` now has `craig_420`: SIGN_1 / SIGN_2 CHASE in raised dark blue (#1b4f9c) letters, and SIGN_3
  overridden to "ELLEN FREEMAN / IMMIGRATION LAW" in blue on white. In the app both CHASE signs read in blue on the grey
  render. SIGN_3, SIGN_4 ("4551") and SIGN_6 ("420") are not drawn at the moment because the shared sign-text atlas is
  full (2048 x 4096, 223 faces). They will draw once the atlas has room.
- Tree t373 (-287.7, -59.4; h 9.3, r 6.2, lidar) was removed in `data/landscape/st_nicholas_dithridge.json` (tree_hero_clash
  crown-deep: solid geometry 5.9 m into the crown, trunk 1.1 m off the corner block's S face). That is the building edge,
  not the Forbes kerb line. The real street-tree row in front of the Apartments (t2109 and its neighbours) stays.
- Probe walks: the Craig face of the front addition stops the player at x -279.65. A walk at the 420 door climbs to z 4.46
  (sill 4.496) and stops in the door recess. A walk on the Forbes face stops 0.38 m off the corner block.
