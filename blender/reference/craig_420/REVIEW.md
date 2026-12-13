# 420 South Craig Street (Chase), `craig_420`: independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`: per-object bounds in grid H, materials, massing closure and volume, coplanar same-facing
  overlaps (inside the model, and against craig_418 appended in memory from `blender/craig_418.blend`), `REF_terrain`
  at both doors, along the street faces and in the Forbes recess, probes just outside the SE corner, roof probes,
  glass, materials and the `SIGN_` panels.
- `probe_belt.py`: horizontal rays at the corner block's belt course and piers (what is hit, facing or back).
- `multi.py` (WORKBENCH, back-face culling on, REF hidden except the terrain): `top`, `obl000`–`obl315` (0 = from the
  north), `st_se`, `st_forbes`, `st_craig`, `st_ne`, `corner_se`, `door_420`, `door_4551`, `metal_panel`,
  `add_north_end`, `roof_w_high`, `chimney_e`, `south_mansard`. `close.py` (no shadows): `corner_belt`,
  `corner_belt_up`, `st_se_nosh`, `st_craig_nosh`, `cb_n_return`, `old_s_over_cb`. The thin diagonal streaks in the
  shadowed renders are a WORKBENCH shadow artefact, not geometry (they are gone in the `_nosh` renders).

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `craig_420`).

Frames are from NOTES.md: origin (-294.912, -36.072). Grid H is square to Forbes (18.5°, a = ENE along Forbes, b = NNW).
Grid G is craig_418's grid (1.1°). The model is `CRAIG_420`: 35 mesh objects, 3388 tris, 13 materials, `SIGN_1`–`SIGN_6`.

Evidence:
- I re-ran `hero.mjs verify craig_420 --accept-iou "<placeholder>"` and `hero.mjs stats craig_420`, and the numbers
  match NOTES.md. `hero/verify.json` now holds my placeholder waiver text. The export pass re-runs verify with the real one.
- Google Street View, viewed only (nothing saved or traced):
  - **Nov 2024, Forbes Ave S side at S Craig (4601 / 4607 Forbes panos, heading 315–320).** Both street faces of the
    corner block, the corner pier, the gridded ground-floor windows, the belt, the upper windows, the 4551 awning at
    the W end of the Forbes face, and the addition's fascia behind. **Both CHASE signs are dark blue letters with
    the blue octagon logo on the pale wall.** They are not white letters, which is what NOTES.md says.
  - **Sep 2026, 411 S Craig pano, heading 200.** The old house from the north: the E chimney with arched panels, a
    round-arched dormer, the brick cross gable, more round-arched dormers, six arched second-floor windows, the dark
    bracketed cornice, two N-slope dormers, the addition's white panel fascia, and Subway's brick pier at the N end.
    All of it is as modelled. The old house N wall below the cornice is hidden behind the street tree.
- No Google 3D oblique session in this pass. The massing judgement rests on the lidar fit (roof median 0.031 m, 0 model-only
  cells) plus the massing pass's Google 3D notes, and the Street View views above agree with the roofline.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs residual 0.031 m (target 0.15), p95 0.26 m (target 1.0), bias -0.029, 58 cells, 0 model-only cells. Faces are on the lidar street lines (Craig ~1.4 m E and Forbes ~1.8 m S of OSM, the same shift craig_418 found). The 0.6–0.7 m gap to the Forbes-Craig Apartments stays open. 0 coplanar same-facing overlaps against craig_418. |
| Massing | 4 | There are three parts with the two alignments described in NOTES. All 14 massing solids are closed with positive volume. The mansard (~80°), the low hipped deck, the SW pavilion, two chimneys, the corner block with its roof steps and parapets, the RTU, and the addition roof plane with its fascia all agree with the lidar and with the Street View roofline from the N (`st_ne.png` against the Sep 2026 pano). Not checked against Google 3D obliques in this pass. |
| Old house facades | 4 | The E face matches the Sep 2026 pano: six segmental-arched 2-over-2 windows with white hoods and drop ears, two downpipes, the dark frieze with brackets, the brick cross gable with its small arched window, three round-arched dormers, and the chimney street stack with 2 x 2 arched panels (`st_craig_nosh.png`, `st_ne.png`, `chimney_e.png`). The N slope has two dormers, which the pano also shows. **Against it:** the N wall below the cornice is plain brick over a ~4.4 m tall area visible above Subway's roof. That is unverified (the tree hides it) and flagged in NOTES. W is hidden by the Apartments. |
| Corner block facades | 4 | Bay layout, piers, cast-stone stall risers, 4 x 4 / 2 x 4 gridded windows, grey metal infill with the high window, belt, three upper windows per face, and the cornice. All read as in the Nov 2024 pano (`st_se_nosh.png`, `obl135.png`). **Against it:** the pier, belt and frieze stop square at the obtuse SE corner and leave an open wedge notch there (defect 2). The high window glass sits 2 mm in front of the metal panel (defect 3). |
| Front addition | 4 | White piers, silver 5 + 4 + 1 column storefront, the "420" glass door with transom, the projecting light band, and the white panel fascia with joints and coping (`door_420.png`, `st_craig_nosh.png`). The fascia in the pano reads light grey with vertical joints, a fair match. |
| Roofs | 4 | Membrane on the corner block, the addition and the deck, slate mansard and pavilion, the RTU, corbelled chimney caps, and the dark curb along the deck edge (`roof_w_high.png`, `obl*`). Only one RTU was modelled and no small vents (NOTES: not in the lidar). The chimney caps' top faces are coplanar with the chimney tops, but they are the same material, so nothing shows (audit). |
| Entrances & street | 5 | **"420" door** (Chase entrance, W (-280.42, -37.87)): threshold top 4.501–4.505. Terrain is 4.46–4.49 at the glass line and 4.42 at 0.8 m out, so the sill stands 1–4 cm above the sidewalk, the door is not buried, and the riser is ≤ 0.05 m. **"4551 Forbes" door** (W (-286.54, -57.26)): the recess floor top is 4.11, at or above the terrain everywhere in the recess (terrain 4.00–4.11), and the step up from the sidewalk at the recess mouth is 0.11 m. The awning valance is at 6.95, ~2.8 m clear. There are no steps or rails, nothing blocks either approach, and both door leaves are in the collider. No corner entrance is invented (Street View shows a solid corner pier). |
| Ground contact | 5 | All walls start at the buried base Z 3.50, below every sidewalk sample (3.86–4.52). Store bases sit at ground + 0.35, the recess floor follows the high side of the terrain, and nothing floats or is buried. |
| Model quality (web) | 4 | 3388 / 60k tris, SHADOW 190 / 3k, COLLIDER 2338 / 16k, 13 shared material names, glass named `*Glass*` and double-sided, opaque materials culled, detail collections `cm_collide = 0`, no zero-area faces, all massing manifold. **Against it:** defects 2 and 3. Of the 22 coplanar pairs, all others are hidden (party and inside faces, parts under the cornice), same-material (chimney caps, hood mouldings) or sub-0.05 m² junction slivers (defect 5). |
| Signs | 3 | `SIGN_1` / `SIGN_2` "CHASE" (Forbes / Craig), `SIGN_4` "4551" (awning valance), `SIGN_6` "420" (transom) are 10-tri boxes with `text` and the largest face outward. `SIGN_3` and `SIGN_5` are `(...)` notes. **Against it:** the CHASE letters are dark blue in Street View. With no `data/signs.json` entry, the runtime's hero default (`#f2f2f2` letters, no background, src/render/text.ts `HERO_DEFAULT`) puts near-white letters on the pale grey stucco panel, so the bank's name will barely read from the intersection (defect 1). |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.031 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.26 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.6049 | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.7509 | |
| cells_lidar_only_beyond_1m | 228 | explained |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

**The waiver reason in NOTES.md is fair.** `src/_audit.json` puts the lidar-only cells on the Forbes-Craig Apartments
(74, a 17 m wall 0.6 m W of ours), on Subway (71), and on the street trees (163). The 10 cells inside the OSM outline are DSM smear
across the 0.6 m gap. The footprint is only ~220 m², so the 6 m ring dominates the union. `dsm_max_in_footprint`
22.34 against `model_max_z` 19.42 is that same smear from the Apartments' roof (h ~17, Z ~21.7). None of it is
geometry we are missing.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The CHASE signs will draw near-white letters on the pale grey panel. The real letters are dark blue.**
- **Where:** `SIGN_1` (Forbes face, H a 3.08..7.12, b -23.40, Z 9.77..10.62, centre about W (-285.0, -57.5)) and
  `SIGN_2` (Craig face, H a 10.0..11.0, b -22.4..-18.4, same Z, centre about W (-278.4, -53.0)). Both are
  `MAT_StuccoGrey` panels with `text` "CHASE". NOTES.md "Signs" assumes the runtime's default white letters.
- **What happens:** src/render/text.ts draws hero signs without a style with `HERO_DEFAULT` = `#f2f2f2`, no background.
  On the stucco (linear 0.70, about sRGB 0.85) that is almost no contrast. Street View Nov 2024 (4601 / 4607 Forbes
  panos) shows dark blue "CHASE" letters followed by the blue octagon logo on both faces. The bank's sign is the main
  thing a visitor reads at Forbes / Craig.
- **Fix (hand-off to the integrate step, because `data/signs.json` is a shared file):** add a `craig_420` entry with
  `SIGN_1` and `SIGN_2` = `{ "style": { "font": "sans-bold", "colour": "#1b4f9c", "background": "none", "align": "center", "effect": "raised" }, "source": "Street View Nov 2024, Forbes / S Craig: dark blue CHASE letters with the blue octagon logo on the pale grey render" }`.
  While there, add `SIGN_3` with a dark blue style and real wording if the integrator wants it drawn. Also correct
  NOTES.md "Signs", which says white letters. The octagon logo stays unmodelled: a logo can't be faked with boxes.

### LOW

**2. Open wedge notch at the SE corner: pier, belt course and frieze stop square at the obtuse corner.**
- **Where:** the corner block's SE corner, W (-278.24, -55.11), Z 3.50..8.79. In `src/facades.py`: the Forbes corner
  pier `pier(FS, S2_mb, sA(9.44), L_S, ..., sides="FLT")` and the Craig corner pier
  `pier(FC, C_mb, 0.0, sV(-19.00), ..., sides="FRT")` (0.08 m proud). The belt course `FS.box(... Z_BELT0, Z_BELT1, ..., "FTDL")` and
  `FC.box(... "FTDR")` are 0.12 m proud, and the frieze boxes are 0.03 m.
- **What happens:** the interior angle at this corner is ~104°, so the two faces' outward normals are ~76° apart. Each box ends
  on a plane square to its own face, and neither has an end cap at the corner, so an open 76° wedge (radius 0.08 /
  0.12 m) is left at the arris. From the SE you see into the uncapped box ends, with the bare massing corner behind
  (`corner_belt.png` shows the belt tops not meeting, and the audit's SE-corner probes find only `M_Corner` 0.064 m out
  on the diagonal at belt height). It is the most-viewed corner of the building, but everything there is the same
  stucco, so it shows as a small step in the belt and pier edges, not as a hole.
- **Fix:** build the corner pier, belt and frieze as one mitred run around the corner. The cornice already does this
  with `strips()`: e.g. `strips(S2_mb, [CB[0], CB[1], CB[2]], 0.12, Z_BELT0, Z_BELT1, STUCCO)` for the belt (and the same
  with d 0.08 for the pier over Z_BASE..Z_BELT0 limited to the corner bays, d 0.03 for the frieze), and drop the
  matching per-face boxes. The other way is to extend each box past the corner to the intersection of the offset lines and cap it.

**3. The metal panel's high window glass is only 2 mm in front of the panel.**
- **Where:** `F_CornerS_skin`, Forbes face, H a 3.48..4.90, Z 6.95..7.85, about W (-283.8, -57.0). The panel is
  `FS.box(S2_mb, sA(2.60), sA(5.16), 0.0, 0.03, Z_PLINTH, Z_GW1, MGREY, "FLRT")` and its front is at w 0.030. The window is
  `grid_glass(FS, ..., 6.95, 7.85, 1, [], GLASS, TRIM_D, w=0.032, ...)` at w 0.032.
- **What happens:** the audit lists a 1.28 m² near-coplanar pair (`MAT_MetalGrey` / `MAT_GlassDark`, both facing S,
  2 mm apart). That is fine in Blender and at close range, but at 20–40 m across the intersection the runtime depth
  buffer can let the grey panel flicker through the dark glass.
- **Fix:** set the window back into a reveal instead of on top of the panel. Split the panel box around the window
  (four boxes: below Z 6.95, above 7.85, and left / right of a 3.48..4.90) and put the glass at w 0.012 with the frame at
  w 0.012..0.042. Or, more cheaply, keep the panel whole and move the glass to w ≥ 0.045 with the frame depth to match.

**4. The old house N wall is a ~10 m x 4.4 m blank brick field above Subway.**
- **Where:** `M_Main` N face, H b -0.35, a -0.30..9.55, Z ~9.5 (Subway roof) to 13.87, about W (-290.4, -35.0).
- **What happens:** it is plain massing brick. The Sep 2026 411 S Craig pano can't see it (street tree), and NOTES lists
  it as open. Real Second Empire houses usually carry second-floor windows on a side wall this exposed. It reads
  blank from Craig St northbound and from the Subway roof side.
- **Fix:** none required unless better evidence turns up (e.g. a leaf-off Street View date from the N kerb, or the
  Google 3D 180 / 225 obliques). If windows are found, reuse `oh_window(FN, ...)` at the same sill and spring heights as the
  E face.

**5. Small coplanar slivers where the corner block cornice meets the old house cornice.**
- **Where:** the junction of `F_CornerCornice`'s N return with `M_Cornice`, H a 9.55..9.80, b -17.00..-16.78,
  Z 13.87..14.17, about W (-280.9, -49.1). The audit pairs are `MAT_TrimDark` / `MAT_StuccoGrey`, 0.047 + 0.027 m² on the
  b = -17 plane facing S, and 0.032 m² on the Z 14.17 top. Also, the first old house E bracket (b -16.82..-16.68, Z
  13.51..13.87) and the frieze end run 4 cm into the return's frieze.
- **What happens:** almost all of it is hidden under the return's corona or inside the corner block roof. At most a few
  centimetres can flicker, and only from the corner block roof.
- **Fix (optional):** stop `M_Cornice`'s E overhang at b ≥ -16.78 (or start the first E bracket and the frieze at
  s ≥ 0.30), so the two cornices meet without sharing planes.

**6. Hand-offs (not model defects).**
- `data/signs.json`: defect 1. Optionally `SIGN_3` (dark blue on white, "ELLEN FREEMAN / IMMIGRATION LAW") if the integrator
  wants it drawn.
- Landscape (NOTES "Landscape hand-off"): the signal / street-light pole and tactile ramp at the SE corner, the Craig
  planter and lamp post with hanging basket, the Forbes litter bin and bike rack, and the street trees.
- With craig_418 shipped, the addition's N end face at G v = 0 and the old house N wall below Z ~9.5 are covered by
  Subway (`add_north_end.png` shows them bare without craig_418). Check this in the app at integrate.

## Uncertainties (not scored as defects)

- Old house E window positions are good to ±0.5 m (two camera fits, NOTES). The Sep 2026 pano agrees on the count and order.
- Whether the addition's projecting band (Z 7.75..8.35) is light or dark. NOTES massing says "dark sign / canopy strip"
  and the facade pass made it light. The panos I viewed are too far or too oblique to settle it.
- The corner block colour: modelled as `MAT_StuccoGrey` (linear 0.70). In the Nov 2024 sun it reads close to white, and in
  shade light grey. Acceptable.
- Massing not re-checked against Google 3D obliques in this pass.

## Fixes after review (export pass, 2026-12-13)

All fixes are in `src/facades.py` (re-run headless; pre-pass copies `src/facades_preexport.py.bak` and
`src/_pre_export.blend.bak`). `massing.py` is unchanged. The review audit was re-run as
`renders/review/audit_after_fix.txt`.

| # | Defect | Status |
|---|---|---|
| 1 (medium) | CHASE letters draw near-white on the grey panel | **Hand-off to the integrate step** (`data/signs.json` is shared; lanes can't edit it). Add `"craig_420": { "SIGN_1": { "style": { "font": "sans-bold", "colour": "#1b4f9c", "background": "none", "align": "center", "effect": "raised" }, "source": "Street View Nov 2024, Forbes / S Craig: dark blue CHASE letters with the blue octagon logo on the pale grey render" }, "SIGN_2": { same style } }`. Optionally give `SIGN_3` a dark blue style with `override: true` and text `ELLEN FREEMAN\n^IMMIGRATION LAW`. NOTES.md "Signs" now says dark blue. |
| 2 (low) | Open wedge notch at the obtuse SE corner | **Fixed.** The corner pier (d 0.08, Z_BASE..Z_BELT0, from Forbes a 9.44 round the corner to Craig v -19.00), the frieze (d 0.03) and the belt course (d 0.12) are now mitred `strips()` runs over the corner (in `F_CornerE_skin`); the per-face boxes are gone. The audit's SE-corner diagonal probes now hit `F_CornerE_skin` at 0.013 m at Z 6.0, 8.0, 8.5 and 8.7. |
| 3 (low) | Metal panel's high window glass 2 mm in front of the panel | **Fixed.** The panel is split into four boxes around the window, with the reveal faces; the glass is at w 0.012 and its dark frame at w 0.012..0.042. The `MAT_MetalGrey` / `MAT_GlassDark` coplanar pair is gone from the audit. |
| 4 (low) | Blank N wall above Subway | **No change** (no new evidence; as the review advised). |
| 5 (low) | Cornice-junction slivers | **Partly fixed.** The old house E frieze now starts at s 0.04 (clear of the return's 0.04 frieze) with an end cap, and the first E bracket at s 0.30 (clear of the corona). The remaining `M_Cornice` / `F_CornerCornice` slivers (0.03-0.05 m2) sit inside `M_CornerRoof_E` / under the corona and were left. |

New audit entries are stucco-on-stucco back and top faces of the new mitred strips, all inside the wall or under
the belt (same material, hidden), plus one `M_Corner` / `F_CornerS_detail` pair that is an audit artefact (normals
grouped at 2 decimals; the frame front is really 4.2 cm in front of the wall).

**After the fixes:** 3446 Blender tris (3386 in the glb), shadow 190, collider 2396 (no collapse), 13 materials, box UVs
on every mesh. Verify unchanged: roof median 0.031, p95 0.26, 0 model-only cells, `iou_lidar_tolerant` 0.6049, run
with the waiver from NOTES ("lidar-only cells are the neighbours: Forbes-Craig Apartments way/810153981 (0.6 m W gap),
Subway way/272917029 (hero craig_418), and the Forbes / S Craig street trees (src/_audit.json); the 10 cells inside OSM
are DSM smear across the 0.6 m gap to the Apartments; 0 model-only cells"). Door sills unchanged: "420" 4.496,
"4551" 4.122. Pack ok: 145.1 kB, 8 meshes, 13 primitives. `hideProcedural` is empty (no other OSM way is covered;
Subway is its own hero).
