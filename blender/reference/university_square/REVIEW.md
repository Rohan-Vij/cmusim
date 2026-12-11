# University Square: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it: the .blend was never saved. Probes ran
in Blender `-b` with no `save_mainfile`:
- `renders/review/audit.py` writes `audit.txt` and `lidar_only.json`. It is adapted from the fairfax_apartments review,
  plus a sign-vs-glass overlap check and ground/collider profiles in front of each documented door.
- `renders/review/multi.py` makes the WORKBENCH review renders.
- `renders/review/svmatch.py` makes the pano-matched render.

The Chrome session and the renders held a `render-lock.mjs` slot (owner `university_square`). I opened one tab, and it
was closed afterwards.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) use the NOTES.md frame (TH = 5.51°, +u ENE along
Fifth Ave, +v NNW away from Fifth; the S faces look onto Fifth Ave). Model: `UNIVERSITY_SQUARE` in
`blender/university_square.blend`. It has 125 mesh objects, 42,698 tris, 7 materials, `SIGN_1` and `SIGN_2`, and is built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify university_square` and `hero.mjs stats university_square`, re-run today. They match the facade pass.
- `_pts.npy` (ref.json points, (u, v, z)): 1 m min/max-z grids over the three courtyard entrances and the courtyard
  objects.
- WORKBENCH renders in `renders/review/` (REF hidden except terrain):
  - overview: `top`, `obl000`…`obl315`, `roof`
  - eye level: `sv_mid`, `sv_east`, `sv_west`, `entrance`, `service`, `craig`, `neville`, `delivery`, `north`, `ne_arm`,
    `nw`, `se`
  - pano-matched: `svm_mid30`
  - `sv_mid.png` was overwritten by my render from the same pano.
- Google Maps 3D, viewed only, nothing saved or traced: top-down, obliques looking N (from Fifth Ave), S (from Park
  Plaza), NW (from the SE corner) and NE (from the Craig/Fifth corner).
- Google Street View, viewed only, nothing saved or traced:
  - Fifth Ave, Sep 2026, pano `9fhoiEGPIh9Tyb2dFhjIAA`, headings 345 and 6 (zoomed): **the W courtyard and its glazed,
    lettered main entrance**. No earlier pass had looked at this one closely.
  - Fifth Ave, Sep 2026, pano `g5rL1jZ3SyWp1PAqQsZAnA`, headings 22 and 30 (zoomed): the middle courtyard corner, the
    E leg W face base and the lamp post "4615".
  - Fifth Ave, Sep 2026, pano `GXSruw2IVyYRTLgaJ_wUKg`, headings 5 and 45: the E leg end with its steel door, the
    E courtyard loggias and the E fin wall.
  - N Craig St, Nov 2024, pano `Yx7yemUxEJrf1g3gEn9puw`, heading 85: the W block W face.
  - N Neville St, Mar 2025, pano `EbdhVLvO_g6yHY3lnnhOlg`, headings 265 and 250 (zoomed): the E block E face, the
    lettering, the lamp, the "4625" plaque, the garage and the podium.

**Identity confirmed.** The plan matches Google 3D: the double-H bar with legs, the W and E end blocks, and the angled
NE arm over the podium. The lettering "UNIVERSITY SQUARE" is over the W courtyard entrance and "UNIVERSITY SQUARE NO 1 /
DELIVERY ENTRANCE" is on N Neville St. The building is cmu:false.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.05 m, p95 0.22 m, bias +0.03, 0 model-only cells, `model_max_z` 41.63 vs DSM 41.65. Every wall is on a lidar edge. Tolerant IoU 0.8927 misses the 0.95 gate. The waiver holds: all lidar-only cells are vegetation outside the outline (see below). |
| Massing | 4 | Bar, 4 legs, end blocks, NE arm, podium, fins, both penthouse groups with lift overruns and the hatches all match the Google 3D obliques. The fins rise above the roof as in 3D. Lost: the loggia recesses (defect 3), and the fin material (defect 4). |
| Fifth Ave / courtyard faces | 3 | The cast-stone base storey with high windows, the 8 brick rows above, the leg-end column order (pair-pair-single-single and its mirror), the six balcony stacks in the inner corners and the steel door in the E leg end are all right. Wrong: the stacks are flat glazing with a 0.30 m slab where the real ones are dark recessed loggias (defect 3). The middle-court base corner is wrong (defect 2). The stone base ledge is missing (defect 7). |
| Side elevations (Craig, Neville) | 4 | Craig: single + 4 pairs + single, 8 rows, brick to grade, grilles under the lowest row. This matches pano `Yx7yemUx` column for column. Neville: the same 6 columns, the white sectional garage near the N end, the delivery door near the S end, and the brick podium with two rows and a louvre. Wrong: `SIGN_1` sits on the floor-1 windows (defect 5). |
| Rear (N) faces, NE arm, podium | 3 | The window rhythm is inferred, not seen at eye level, but it is plausible against the Google 3D oblique from the N: dense pairs and singles on the bar N face, the arm and the legs. The car park in the north yard has cars. No rear doors are modelled; none were confirmed or ruled out. |
| Entrances | 2 | **The real main entrance is missing.** In the W courtyard it is a glazed storefront in a stone surround lettered "UNIVERSITY SQUARE", under a lamp (defect 1). The modelled "main entrance" (a glazed double door and sidelight on the bar S face at u −198.4) is a grilled window in reality. The door there is on the E leg's W face (defect 2). The service door (E leg end), delivery door and garage (Neville) are right and on grade. |
| Roofs | 4 | Membrane at 32.52 on the points, a coping ring, fins above the roof, brick penthouses with lift overruns (the tall E/W "chimney" stacks seen in 3D), and hatches. The roof clutter is sparse: 3D shows dozens of small vent caps, against 11 fans in the model (defect 8). |
| Ground contact | 5 | The `audit.py` BURIED list is empty. Skins run 0.3 m below the DEM. The door probes give a main landing 7.37 on grade 7.27–7.28, the service door 6.89 on 6.77–6.89, the delivery door 5.88 on 5.84–5.94 and the garage apron 5.44 on 5.37–5.49. No floating or buried openings. |
| Walkability | 4 | Every landing is ≤ 0.10 m above the grade in front of it. Steps are only generated for drops > 0.2 m (risers ≤ 0.30). No rail or lip blocks a door. The landings of the moved / new doors (defects 1–2) must keep this: the grade at both new door positions is 7.2–7.35 and flat. |
| Model quality (web) | 4 | 42,698 / 60k tris. 7 shared-name materials, `MAT_GlassDark` the only glass (double-sided). SHADOW 544 / 3,000. COLLIDER 15,397 / 16,000, which is tight (see the notes for the export lane). Every massing volume is closed (0 non-manifold edges). Every detail object has `cm_collide = 0`. Problem: the sill top is coplanar with the reveal floor on every window (defect 6). |
| Signage | 3 | `SIGN_1` / `SIGN_2` are flat 10-tri panels with real `text`, which is right in principle. `SIGN_1` is oversized and overlaps two windows (defect 5). The most prominent lettering on the building ("UNIVERSITY SQUARE" over the W courtyard entrance) is missing (defect 1). |

## Lidar metrics

`hero.mjs verify university_square` (re-run 2026-12-11, unchanged from the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.05 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.22 m | ≤ 1.0 ✔ |
| roof_bias_median | +0.03 m | |
| iou_lidar (raw) | 0.8183 | |
| iou_lidar_tolerant | **0.8927** | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.9377 | |
| cells lidar-only > 1 m | 493 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 41.63 / 41.65 | |

The worst roof cells are the two fin walls: model 33.73–33.79 against DSM 32.5 at world (−192, 267…274) and
(−290, 257…265). The raw points put the fin tops at 33.69 (massing NOTES), so the 1 m DSM is smoothing them away. This
is not an error.

**My classification of the 493 lidar-only cells** (`audit.py`, the same masks as verify):

| Class | Cells | Where |
|---|---|---|
| multi-return (trees) | 275 | |
| solid > 4 m | 88 | All 88 are in tree positions. Each has 1–14 points, with crown-like spreads up to 1.5 m and h 4–14 m. |
| low < 4 m | 76 | hedges and shrubs |
| DSM-only, no points | 40 | crown and roof-corner edge smear |
| crown tops > 14 m | 13 | |

The 88 "solid" cells, by group:
- the W courtyard tree group, u −251…−247, v 262…272
- the Fifth Ave street trees S of the E leg, u −192…−181, v 255…260
- the E courtyard trees, u −181…−167, v 269…277
- the N Neville trees, u −162…−149, v 298…332
- the evergreen on N Craig St at the W block's SW corner, u −279…−269, v 272…285. It is visible in pano `Yx7yemUx`.
- one round 3 m crown, top 11.5, in the middle courtyard at u −215…−212, v 275…278. It is domed, 11.6 at the centre
  and 10.9 at the rim.

One cell lies inside the outline, at (−160.1, 318.8), z 11.55. That is the podium/arm gap edge that the massing NOTES
already explain. None of the cells is a missing part of University Square, so the NOTES waiver reason stands as written.

## Prioritized defects

### HIGH

**1. The building's main entrance (the W courtyard, "UNIVERSITY SQUARE") is missing.**
- **Where:**
  - Bar S face in the W courtyard: `F_Body_S2_skin` / `F_Body_S2_detail`, v 280.61, u −263.0…−245.69.
  - The entrance is in the corner against the W leg's W face (u −245.69), directly under the balcony stack
    u −248.94…−245.94. The model has blank cast stone there today, because the balcony skip zone (`W.bal_skip`) keeps
    windows out.
- **Evidence:**
  - Pano `9fhoiEGP…`, heading 6, zoomed: a light stone surround about 4.5 m wide, running from the W leg's W face
    westward. Its top is at about the cast-stone base top (≈ 10.2–11.1).
  - Inside the surround is a dark aluminium storefront about 3.2 m wide × 2.6 m tall: a sidelight, a pair of glass
    doors, a sidelight, and a transom across the top.
  - Raised letters **"UNIVERSITY SQUARE"** sit above the transom, with an illegible number line under them. A wall
    lamp sits above the lettering. A small dark plaque is to the W of the doors.
  - A walk and a lamp post lead to it from Fifth Ave. The floor-2 loggia of the stack is directly above.
  - The raw points have no returns at u −250…−246, v 275…280, so nothing projects more than about 0.5 m: the surround
    is shallow, not a vestibule.
  - The grade is flat: 7.23 at the door, 7.34 on the walk.
- **Fix:** in `facades.py`, after the balcony block, add a branch for the bar S face whose span contains u −248.
  1. Storefront: `door(W, sc, 1.70, zs, 2.40, glazed=True)` at `sc = W.s_at_u(-248.0)`, plus sidelights
     `door(W, sc ∓ 1.25, 0.70, zs, 2.40, glazed=True)`. Here `zs = W.ground(sc - 1.7, sc + 1.7, w=0.6, fn=max) + 0.03`
     (≈ 7.26–7.37). Add a 0.25 m glazed transom band above, to zs + 2.65.
  2. Surround: a `MAT_CastStone` frame 0.20 m proud of the skin (w OFF…OFF + 0.20), u −250.4…−245.75, from grade to
     10.20. It must stay under the floor-2 balcony slab, which spans 10.25–10.45 and is 0.30 deep. Put it in
     `F_Body_S2_skin`, so it collides; its face stays ≤ 0.3 m out.
  3. `SIGN_3`: a flat panel, `text = "UNIVERSITY SQUARE"`, about 2.6 × 0.28 m, centred on sc at z ≈ zs + 2.75…zs + 3.03
     (above the transom), on the surround face. Give it the cast-stone material so only the letters show. Add a
     `data/signs.json` style for raised metal letters if one exists for `SIGN_1`.
  4. `lamp(W, sc, zs + 3.10)` above the lettering.
  5. `landing(W, sc - 2.0, sc + 2.0, zs, 1.6)`.
  6. Record it as the **main entrance** in NOTES.md "Entrances" and in the manifest `viewpoints`: world
     (x, y) ≈ G(−248.0, 279.0) = (−273.6, 253.9), with the eye on the walk at about u −248, v 266, looking +v.
     acceptance step 4 needs this.
  7. Keep the balcony stack above it.

**2. The middle-courtyard "main entrance" is on the wrong face.**
- **Where:**
  - On the bar S face (`F_Body_S6_*`, v 280.61, u −232.12…−196.38), `facades.py` "main entrance" block: the glazed
    double door (2.00 m) at u −198.4 and the 0.90 m sidelight at s − 1.55, both from `zs` 7.37 to 9.77, plus the
    landing `landing(W, sc - 2.10, sc + 1.10, zs, 1.50)`.
  - Renders: `entrance.png`, `svm_mid30.png`.
- **Evidence:**
  - Pano `g5rL1jZ3…`, heading 22, zoomed: under the E balcony stack, the bar S face base holds only a dark window
    (≈ 1.5 m wide) and a smaller window with a grille. There is no door.
  - The openings are **round the corner on the E leg's W face** (u −196.38):
    - a dark single door (≈ 1.0 × 2.2 m), the first opening S of the corner, at v ≈ 278.2
    - then three tall, narrow glazed panels (≈ 1.0 × 2.1 m, sills ≈ 0.3 m above grade) under the next columns, at
      v ≈ 275.3, 272.4 and ≈ 269
    - small sconces beside them
  - The walk and the "4615" lamp post (landscape) lead to that face. On the floors above, the first three window
    columns from the corner on that face are **singles**.
- **Fix:**
  1. In the main-entrance block, replace the door and sidelight on the bar face with
     `window(W, W.s_at_u(-198.9), "pair", ROW_F1)` (or a 1.5 m-wide `strip`) plus a grille-covered `single`. Drop
     that landing.
  2. Add the entrance to the E leg W face: `MAIN = find("Body", "W", -196.38)`. Its a → b runs from v 280.61 (the
     corner, s = 0) to v 261.16. Add:
     - `door(W, 2.4, 1.00, zs, 2.20, glazed=True)` with `zs = ground(...) + 0.03` (grade 7.33) and
       `landing(W, 1.7, 3.1, zs, 1.4)`
     - three 1.0 × 2.1 glazed panels (`door(..., glazed=True)` without landings, or a `window` variant with za = grade
       + 0.30) at s ≈ 5.3, 8.2 and 11.6
  3. In `auto_columns`, let this face start with three singles from the corner (pass an explicit `cols` list, as for
     the leg ends).
  4. Keep it as a secondary entrance in NOTES.md (the "4615" walk).

### MEDIUM

**3. The balcony stacks read as flat glass walls; the real ones are recessed loggias.**
- **Where:**
  - The `BAL` loop in `facades.py`: six stacks × 8 floors on the bar S faces (u ranges in NOTES).
  - The glazing is at `G_W` (0.02 m), set in a slab 0.30 m deep (`BAL_D`) with a rail at 0.37.
  - Renders: `entrance.png`, `sv_mid.png`, `sv_east.png`, `obl000.png`.
- **Evidence:**
  - Every pano and both Google 3D obliques from the S and SE show each stack as a column of **dark voids about 1 m
    deep**, with white rails near the wall plane and slab edges barely proud. The E-court stack beside the E fin is the
    clearest (pano `GXSruw2…`, heading 5, zoomed; and the 3D view from the SE).
  - The lidar's lack of returns more than 0.3 m out of the walls (massing NOTES) agrees with a recess, not a projection.
- **Fix (preferred):**
  - In `massing.py`, notch `M_Body` at each stack: 3.0 m wide × 1.0 m deep, from FLOOR_Z[0] − 0.20 (10.25) to 32.20
    (under the roof slab).
  - Build it as the existing prism minus a slot (plan notch), plus a plug box per stack for 4.15…10.25 and another for
    32.20…32.56. That keeps the roof field unchanged for verify.
  - In `facades.py`, the `Wall` segmentation then gives the notch three faces. Skin its back face with the glazed door
    + window (the current glazing pattern) and its two cheeks with brick.
  - Each floor gets a concrete slab edge flush with the wall (w 0…0.05) and the existing picket rail at w ≈ 0.05.
- **Fix (cheap alternative, if the massing must not change):**
  - Keep the geometry. Add brick cheek walls 0.30 m deep (`box`, w OFF…OFF + 0.30) on both sides of each stack, and a
    concrete soffit under each slab. Use `MAT_GlassDark` at full height between floors, so the stack reads as a
    recess.
- **Collider:** either way, the added cheeks are small. Check the COLLIDER budget (15.4k / 16k today).

**4. The fin walls are red brick; the real E fin is a light, plain (stucco/concrete-coloured) wall.**
- **Where:** `M_Firewall_E` / `M_Firewall_W` and their skins `F_Firewall_E_*`, `F_Firewall_W_*`. `m_of()` returns
  `BRICK` for `kind == "fin"`. The same applies to the parts of the E/W block return faces that the fins skin.
- **Evidence:**
  - Pano `GXSruw2…`, heading 5, zoomed: the E fin is a grey-beige full-height strip with no openings, rising above the
    E block roof. The brick beside it, in the same shade, is clearly red.
  - The Google 3D view from the SE shows the same light strip from grade to above the parapet.
  - I could not see the W fin's colour clearly. The NE-looking 3D oblique only shows its top, which is light. Assume
    the W fin is the same by symmetry, and check one W-side pano before changing it.
- **Fix:** in `m_of()`, return `STONE` (`MAT_CastStone`) for `W.vol["kind"] == "fin"`. Use `MAT_Concrete` if a cooler
  grey is wanted. Leave its coping concrete. No geometry change.

**5. `SIGN_1` (N Neville St lettering) overlaps two floor-1 windows and is about 1.7× too long.**
- **Where:**
  - `SIGN_1` is on `F_Body_E13` (E block E face, u −154.91): centre (−154.79, 280.5), z 8.50–8.92, 3.80 × 0.42 m.
  - `audit.txt` `SIGN_OVER_GLASS` finds 0.27 m overlaps with the floor-1 glazing at v 278.96 and v 282.33 (z 8.65–10.05).
  - Render `delivery.png` shows the panel across the lower part of both windows and their sills.
- **Evidence:** pano `EbdhVLvO…`, heading 250, zoomed:
  - "UNIVERSITY SQUARE NO 1" / small "DELIVERY ENTRANCE" is about 2.1–2.3 m long, with letters about 0.2 m tall,
    **between** two window rows.
  - From the bottom up, the stack is: door, the "4625" plaque, the lamp, then the lettering.
- **Fix:**
  - Make `SIGN_1` 2.30 × 0.24 m at z 8.32–8.56 (below the F1 sill box, which starts at 8.58), centred on `sd + 0.5`.
  - Lower the lamp to zd + 2.07 (7.95–8.31, so it clears the sign), and reduce the delivery door height to 2.05 m so
    the lamp clears the door.
  - There is no height left between the door head and the lamp. Put `SIGN_2` "4625" (0.42 × 0.20) beside the lamp
    at s = sd + 0.45, z 8.00–8.20, instead of at mid-door height.
  - Re-run the audit: `SIGN_OVER_GLASS` must be empty.

**6. On every window, the sill top is coplanar with the reveal floor, so they z-fight.**
- **Where:** `window()` builds the sill box ("FT") with its top at `za`, spanning w 0…0.15. `build_skin()` builds the
  reveal floor `rect_z(a, b, G_W, OFF, za, 1, mm)` at the same `za`, spanning w 0.02…0.10. `audit.txt` COPLANAR lists
  the `MAT_Concrete` / `MAT_BrickRed` pairs on every face: 99 + 96 + 81 + 67 + 64 + … hits. On the court faces the
  ground row pairs with `MAT_CastStone`.
- **Failure:** in the runtime, every window sill flickers between concrete and brick when seen from above, from a
  neighbouring roof or high camera.
- **Fix:** in `build_skin()`, skip the reveal floor face for holes that get a sill (all window holes), or start the sill
  box at w = OFF and raise its top to `za + 0.012`. That also saves about 1.2k tris.

### LOW

**7. The cast-stone base has no ledge.** The lidar has a 1 m strip of returns at z 11.1–11.2 just outside the W faces
of both legs: u −246, v 270–275 and u −197, v 268–274. That is the top of the base storey. Pano `g5rL1…`, heading 22
shows a stone ledge where the brick sets back above the base. Fix: on `court` faces, put the cast-stone skin 0.10 m
further out (w OFF + 0.10) below `BASE_TOP`, with a 0.12 m sloped or flat stone cap at 11.12. This only matters at eye
level.

**8. Roof clutter is sparse.** Every Google 3D oblique shows several dozen small light vent caps spread over all the
roofs, about every 6–8 m along the bar and the legs. The model has 11 fans and 3 hatch lids. Fix: add about 25 more
0.35 × 0.35 × 0.4 m caps (`MAT_MetalPanel`, `F_Roof_detail`, `cm_collide = 0`) on a regular grid along each wing's
centre line. That is about 300 tris.

**9. On the Craig St face, AC sleeves are stacked on the grilles under the lowest row.** In `craig.png`, columns 2–3 have
a sleeve and a grille one above the other under the floor-2 windows. Fix: in the W-face branch, call `place_columns`
with `ac=False` for `ROWS_UP[0]`, or skip the sleeve when a grille is drawn there.

**10. Coplanar same-material skins.** Two pairs share a plane in `MAT_BrickRed`:
- `F_PH_E_E1_skin` / `F_PH_E_EastWall_E1_skin`: 5.35 × 6.55 m at u −183.1.
- `F_Firewall_W_N2_skin` / `F_Chase_N2_skin`: 25 × 0.2 m.

The material and the UVs are the same, so no flicker is visible. Optionally clip the inner one. If defect 4 changes the
fin material, the second pair becomes brick against stone and does need clipping.

**11. Unverified, left as they are:**
- The doors on the rear (N) faces and in the north-yard car park. No pano reaches them.
- A possible door in the E courtyard: trees hide its base in every pano.
- The podium's use.
- The exact window-row heights on the downhill Neville face. My rough reading of pano `EbdhVLvO`, scaled from the
  garage door, puts the two lowest rows 0.5–1 m higher than ROW_B / ROW_F1, but the garage height is assumed, so this
  is not actionable.

**12. Site items (landscape / integration, not this hero):**
- The walk and lamp post to the W courtyard entrance (defect 1), and the flagpole and lamp in that courtyard.
- The "4615" lamp post and walk in the middle courtyard.
- The hedge and planting strip on N Craig St, and the evergreen at the W block's SW corner (keep it; its trunk is
  outside the model).
- The Neville apron, parking strip and AC condensers.
- The north-yard car park.
- `tree_hero_clash.py` should keep the W courtyard tree group and the E courtyard trees. Their trunks are in the open
  courtyards.

## Notes for the export lane

- Fix order:
  1. Defect 1 (new main entrance + `SIGN_3`).
  2. Defect 2 (move the middle entrance to the E leg W face).
  3. Defect 5 (`SIGN_1` position).
  4. Defect 6 (sill coplanarity, which also frees tris and collider budget).
  5. Defect 4 (fin material).
  6. Defect 3: either option, preferred first.
  7. Optionally defects 7–9.
- Re-run `facades.py` (and `massing.py` first if you take defect 3's preferred fix). Then:
  1. `hero.mjs verify --accept-iou "<NOTES waiver reason>"`: the roof field must stay unchanged.
  2. `stats`, `export`, `pack`.
  3. `manifest` (cmu:false; no `--hide` needed unless the OSM data has a separate way for the podium/arm, which it
     does not).
- **COLLIDER is at 15,397 / 16,000.** Put new trim (rails, sconces, lamps, transoms, roof caps) in `WINDOW_DETAIL` /
  `ROOF_DETAIL` with `cm_collide = 0`. Only the storefront surround, the landings and the loggia cheeks should collide.
  Defect 6's fix removes about 1.2k visual tris, some of which are collider tris.
- Re-run `renders/review/audit.py`:
  - BURIED must stay empty.
  - `SIGN_OVER_GLASS` must be empty.
  - The window-sill COPLANAR entries must be gone.
  - Check the new `ENTR` profiles: landing ≤ 0.10 m above grade, no riser > 0.30 m.
- Lettering: the runtime draws real font glyphs on `SIGN_` panels. Never model letters as strokes or boxes. The number
  line under "UNIVERSITY SQUARE" is not legible, so leave it out rather than guess.

## Fixes after review (export pass, 2026-12-11)

All in `src/facades.py` (re-runnable; the pass-2 version is `src/facades_preexport.py.bak`); the massing is unchanged.

| # | Defect | Fix |
|---|---|---|
| 1 | Main entrance missing (high) | W courtyard, bar S face at u -248: storefront 3.2 x 2.65 m (0.70 sidelight, 1.70 pair of glazed doors, 0.70 sidelight, 0.25 transom), sill 7.31 on grade 7.22-7.23. Cast-stone surround 0.20 m proud, u -250.4..-245.75, grade to 11.14 (it doubles as the floor-2 loggia parapet; that floor's slab is dropped and its rail stands on the surround). `SIGN_3` "UNIVERSITY SQUARE" 2.60 x 0.28 at 10.06-10.34 on the surround face, lamp above it (10.44-10.80), landing 4.0 x 1.6. Viewpoint `main-entrance-w-courtyard` in the manifest. |
| 2 | Middle-court entrance on the wrong face (high) | Bar face door, sidelight and landing removed; a 1.50 m dark window and a 0.75 m grilled window in the base under the E stack. The E leg W face gets a 1.0 x 2.2 glazed door at s 2.4 (sill 7.37 on 7.27-7.33, landing 1.4 x 1.4), three 1.0 x 2.1 glazed panels at s 5.3 / 8.2 / 11.6 with sills 0.30 m above grade, sconces beside each, and explicit columns single x3, pair, single, pair. |
| 3 | Loggias read as flat glass (medium) | The cheap option (massing unchanged, so the lidar fit is unchanged): 0.25 m wide, 0.32 m deep cheeks either side of every stack (cast stone up to 11.12, brick above, to 31.65), a concrete head slab at 31.45-31.65, glazing full height from slab to slab, slabs without exposed ends. |
| 4 | Fin walls red brick (medium) | `m_of()` returns `MAT_CastStone` for the fins. The W fin was not checked in a pano (no Chrome session this pass); it follows the E fin by symmetry and its light top in Google 3D. The W fin / chase N skins now stop at their seam (no coplanar overlap). |
| 5 | `SIGN_1` over the windows (medium) | `SIGN_1` 2.30 x 0.24 at 8.32-8.56 centred sd + 0.5; delivery door 2.05 m; lamp 7.95-8.31; `SIGN_2` "4625" at sd + 0.45, 8.00-8.20. Audit: `SIGN_OVER_GLASS` empty. |
| 6 | Sill / reveal z-fighting (medium) | Holes with a sill or threshold (all windows, doors, the storefront, the garage) get no reveal floor. Audit: every window-sill COPLANAR entry is gone. |
| 7 | No base ledge (low) | 0.10 m deep, 0.12 m tall cast-stone ledge at 11.02-11.14 on every court face (detail, no collision), broken by the loggia stacks and the entrance surround, mitred at convex corners. |
| 8 | Sparse roof clutter (low) | 32 vent caps 0.35 x 0.35 x 0.40 (`F_Roof_detail`, no collision) along the wing centre lines, clear of the fans and penthouses. |
| 9 | AC sleeves on the Craig grilles (low) | No sleeves on the Craig St face's lowest row; none under the base ledge on the court faces. |
| 10 | Coplanar same-material skins (low) | The W fin / chase pair is fixed (above); `F_PH_E_E1` / `F_PH_E_EastWall_E1` is left (same brick, same UVs, no flicker). |
| 11 | Unverified items | Left as they are. |

Checks after the fixes:
- `hero.mjs verify --accept-iou`: roof median 0.05, p95 0.23, bias +0.03, model-only 0, tolerant IoU 0.8932 (491
  lidar-only cells, all vegetation as classified above), max z 41.63 vs 41.65. `ok: true` with the waiver.
- `hero.mjs stats`: 40,254 tris (pack 40,224 in 7 primitives), 7 materials, shadow 544, collider 15,379 / 16,000
  (no collapse).
- `renders/review/audit.py` re-run: BURIED empty, `SIGN_OVER_GLASS` empty, no sill COPLANAR. The remaining COPLANAR
  hits on the loggia slabs, cheeks and ledge are adjacent faces, not overlapping ones. The audit compares world-axis
  bboxes, and the walls are rotated 5.5°.
- `renders/export/entr_probe.py` (collider-source ray casts in front of each door): main landing 7.31 on grade 7.22-7.23, 4615
  door 7.37 on 7.27-7.33, delivery 5.88 on 5.85-5.93, service 6.89 on 6.73-6.81. Every landing is ≤ 0.10 m above
  grade, so no steps are needed.
- Check renders (WORKBENCH, under the render lock) in `renders/export/`: `main_w`, `main_w_wide`, `leg4615`,
  `loggia_e`, `delivery`, `sv_west`, `craig`, `roof`.
- Export + pack `--glass-id`: `public/models/university_square.glb` 957.3 kB, 7 meshes, 40,224 tris, `pack.json` ok.
- `data/signs.json` (shared) was not edited. If raised-metal-letter styling is wanted for `SIGN_1` / `SIGN_3`, it belongs
  to the integrate step.
