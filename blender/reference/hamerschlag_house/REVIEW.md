# Hamerschlag House: independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model, and I changed nothing in it. Every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. My scripts are in `renders/review/`:
- `audit.py`: object audit (bounds in grid G, bottoms against the DEM), massing closure, buried-glass check, a
  coplanar scan and a lidar-only cell classification. It is adapted from the Welch House review. Output in `audit.txt`
  and `lidar_only.json`.
- `multi.py`: renders (WORKBENCH by default, `--eevee` for daylight). Views: `top`, `obl000`…`obl315` (75 m out, 85 m
  up, named by the world heading the camera looks toward), and eye level `panoA` and `panoB` (the facade pass's Street
  View spots), `w_face`, `w_close`, `col_w`, `n_deck`, `deck`, `ne`, `e_face`, `court`, `s_end`, `sw`, `se`.
- `saw_lidar.py` (pipeline venv, `-I`): raw lidar wall returns against the four sawtooth faces and the end walls. It
  fits the sawtooth direction, depth and setback behind the roof edge.

Each render batch and both Chrome sessions held a `render-lock.mjs` slot (owner `hamerschlag_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+29.4°):
`u = x cos + y sin` runs across the wings (ENE), and `v = −x sin + y cos` runs along them (larger v = NNW). World =
(u·0.8712 − v·0.4909, u·0.4909 + v·0.8712).
Model: `HAMERSCHLAG_HOUSE` in `blender/hamerschlag_house.blend`, built by `src/massing.py` + `src/facades.py`. It has
18 mesh objects, 11,324 tris, 8 materials and no signs.

Evidence used:
- `hero.mjs verify hamerschlag_house --accept-iou "<the existing reason>"` and `hero.mjs stats hamerschlag_house`,
  re-run. Both match the facade pass exactly.
- Raw lidar (`ref.json` points, class-1 returns > 1.5 m over bare earth), checked with `saw_lidar.py` and `audit.py`.
- Google Maps, Dec 2026. I only viewed it; nothing was saved or traced.
  - Satellite/3D top-down.
  - 3D obliques looking SSE (heading 151, onto both N ends and the link), E (heading 90, the whole W face), NNE
    (heading 20, the roofs and S half) and E close (the W face base and the planting W of it).
  - Street View Sep 2022 at the facade pass's pano A spot (world ≈ 517.7, −405.5, heading 120). The only other date
    there is Nov 2020. No Street View shows the 2024 Commons.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | **Roof is excellent:** verify roof median 0.02 m, p95 0.12, bias −0.01; the roof units sit on their lidar bumps (39.5/39.6/40.1 vs DSM 39.3–39.6). Roof edges were fitted on planar returns (\|res\| p50 0.03–0.04). **The walls are not:** `saw_lidar.py` puts the sawtooth tips 0.24–0.46 m behind the roof edge and the N end walls 0.58 m behind it (p10 0.43), while the model has the tips on the edge and the end brick 0.10 m proud of it (defect 2). |
| Massing | 5 | Two canted-end wings, a lower link with a pointed N front and a deck at first-floor level all match the Google top-down and the heading-151 oblique. Each N end has its peak at the inner (courtyard) corner. Wing roofs are flat with a light coping all round. 4 closed prisms in the lidar-true parts. |
| W face (W wing) | 3 | Street View pano A confirms buff panels, dark-brown step faces turned N, one strip window per panel per floor, 10 teeth, tall slot windows in the steps, and a concrete band over square columns. The lidar fit agrees on the direction. But the teeth are 1.05 m deep, not 0.9; they sit 0.4 m too far out (defect 2); and the strip windows are at the wrong end of each panel (defect 3). |
| E face (E wing) | 3 | No eye-level view. The lidar fit (9 teeth) agrees on the direction (steps face N, MAD 0.094 vs 0.136 reversed). Depth is 1.1 and the setback 0.46 (defect 2). The S half is buried by the bank (DEM 34–40), which the model handles by dropping windows. |
| Courtyard faces | 2 | **Reversed.** The lidar on the W wing's court face clearly fits steps facing **S** (MAD 0.104 vs 0.182 for the model's N-facing steps; depth 1.25, setback 0.24). The E wing's court face is a tie (127 pts) and is taken to mirror it (defect 1). No eye-level imagery. |
| N ends | 4 | The Google heading-151 oblique shows a dark slot of two window columns on each N face: about 0.3–0.48 of the face from the peak on the W wing (model 0.42) and about 0.5–0.7 from the NE corner on the E wing (model 0.58). Good. The brick is 0.68 m too far out (defect 2). |
| S ends | 3 | Assumed by symmetry (slot of two window columns). The hill (DEM 30–31 W, 33–35 court, 38–40 SE) buries most of them. No imagery could see them through the canopy. |
| Column storey / Commons | 3 | The 2022 view shows one square column per tooth tip under a **segmented** concrete band that follows the sawtooth. The model puts a column under every second tip and runs a straight slab at the roof outline (defect 5). The 2024 Commons (storefront, door, guard rail, deck fascia) is plausible from CDFD and the deck lidar (29.62, 1,100 pts), but no image shows it (defect 10). |
| Roofs | 4 | Coping 0.10 m over the roof, matching the lidar edge returns (38.70–38.71). Five lidar units, low hatches and vents. Google shows light grey-tan pavers in a grid, lighter than `MAT_RoofMembrane` (0.42 grey); that material is shared, so I note it only (defect 9). |
| Ground contact | 4 | The BURIED list has only storefront and core glazing taken 0.2 m below grade by design (max 0.31 m, never fully buried). Brick skins under the S ends are buried up to 8 m by the hill, which is correct. No floating doors. |
| Model quality (web) | 4 | 11,324 / 60k tris. SHADOW 206 / 3,000, COLLIDER 8,456 / 16,000. 8 materials, so 8 meshes after pack. Glass naming is ok (`MAT_GlassDark`, double-sided). Detail objects carry `cm_collide = 0`. Third-floor slot windows run into the roof slab and z-fight at its soffit (defect 4). Small coplanar sill strips (defect 6), open edges on the proud end skins (defect 7), and slot glass 1 cm off an opaque wall (defect 8). |

## Lidar metrics

`hero.mjs verify hamerschlag_house --accept-iou …`, re-run 2026-12-03. Unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.02 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.12 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.01 m | |
| iou_lidar (raw) | 0.6731 | |
| iou_lidar_tolerant | **0.7688** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.8104 | |
| cells lidar-only > 1 m | 510 | see below |
| cells model-only > 1 m | 2 | target 0 ✘ (explained) |
| model_max_z / dsm_max | 40.10 / 54.59 | the DSM max is canopy over the S end |

My classification of the 510 lidar-only cells (`audit.py`) finds that **none is Hamerschlag structure**:

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 359 | canopy over both S ends, the SE bank and the E side |
| high > 14 m | 13 | crown tops (to 47–55) |
| DSM only (no points) | 13 | interpolated cells under crowns, and smear in the gap to McGill |
| neighbour | 65 | Henderson 47, Boss 7, McGill 7, way/27591674 4 (inside their own outlines) |
| low < 4 m | 34 | 31 cells are the dense mass W of the W wing (u 259–263.6, v −625…−641, top 31.3–32.2, 3.3–3.9 m over grade), **confirmed as vegetation** in the close Google 3D view from the W. The rest are the steps/landing E of the deck (u 308.8, v −617) and two cells in the courtyard (u 281.5, v −649, 2.7 m over grade; see defect 12) |
| solid > 4 m | 26 | McGill/Boss S eaves and rakes along v −602…−605.6 (17), crown edges (287/−649.6, 310/−635, 300.9/−651.6), and the E landing (308.4, −618) |

Both model-only cells (553, −397 deck; 562, −412 link roof) carry lidar returns on the modelled surfaces (deck 29.6,
link 34.0). They drop out only because those surfaces are less than 2.5 m above the interpolated DEM. Keep them.
**The waiver reason in verify.json is fair.** With my counts it would read: "510 lidar-only cells, none Hamerschlag
structure (renders/review/audit.py): 385 canopy (359 multi-return, 13 high, 13 DSM-only), 65 neighbours' roofs
(Henderson 47, Boss 7, McGill 7, way/27591674 4), 17 McGill/Boss eaves in the 2 m gap, 31 cells of the shrub mass W of
the W wing (vegetation in Google 3D), and steps/landings; 2 model-only cells on the deck and link that carry returns".

## Prioritized defects

There are no HIGH defects. The roofs, footprint and heights are lidar-true, nothing floats, and the budgets pass. The
defects below are about the facades: orientation, setback and detail.

### MEDIUM

**1. The two courtyard faces have the sawtooth reversed: their step faces should turn S, not N.**
- **Where:** `F_facade_court` / `F_window_detail` (`HAMERSCHLAG_HOUSE_FACADE_COURT`). These come from `sawtooth(WING_W, 1, "COURT")`
  (the W wing's E face, u 279.77–280.05, v −612.98…−650.20; mid world ≈ 553.9, −412.9) and `sawtooth(WING_E, 7,
  "COURT")` (the E wing's W face, u 290.71–290.94, v −613.84…−650.80; mid ≈ 563.8, −408.1). Renders: `deck.png`,
  `court.png`.
- **Evidence:** `saw_lidar.py` fits a sawtooth to the raw wall returns on each face (z 29.8–37.9, link excluded):

  | face | steps face N (model) | steps face S | depth | tip setback |
  |---|---|---|---|---|
  | W wing W face (268 pts) | **MAD 0.129** | 0.186 | 1.05 | 0.42 |
  | W wing court face (291 pts) | 0.182 | **MAD 0.104** | 1.25 | 0.24 |
  | E wing court face (127 pts) | 0.187 | 0.182 | (tie) | 0.43 |
  | E wing E face (86 pts) | **MAD 0.094** | 0.136 | 1.10 | 0.46 |

  On the W wing's court face, the depth falls steadily over ~2.5 m going S and jumps back over ~1 m. Its panels recede
  going N and the steps face S. The outer faces are the other way, as built. The E wing's court face is a tie on few
  points. I take it as the mirror of the W wing's (the plan is mirror-symmetric about the courtyard, as the outer faces
  are). That one is medium confidence.
- **Fix:** give `sawtooth()` a `steps_face` argument, "N" for the W and E faces and "S" for both court faces. For "S",
  invert `northplus` when placing `a_tip` / `a_in` (tip at the S end of each panel, panel receding going N) and turn the
  step face's normal to S. The windows follow (defect 3: strip window next to the step). The Rooms inset is unchanged
  (depth is per face, below).

**2. Every wall sits 0.25–0.68 m too far out. The real roof overhangs the walls, and the teeth are deeper.**
- **Where:** all sawtooth panels and steps (tips at w = 0 on the roof outline, recess at −0.90, `D_SAW`). The end-wall
  brick skins (`end_wall`, `OFF_E = +0.10`, so 0.10 m *outside* the roof edge). `M_Wing_*_Rooms` (inset `D_SAW` on long
  edges, 0 on the ends). `M_Wing_*_Slab` (full roof outline). Renders: `panoA.png` vs Street View pano A.
- **Evidence:** in `saw_lidar.py`, the tips are 0.24–0.46 m behind the roof edge with 1.05–1.25 m deep teeth (table
  above). The N end walls are 0.58 m behind it (W wing p10 0.43, p50 0.58, p90 0.67, 248 pts; E wing p10 0.48, p50 0.59,
  386 pts). The Street View shows a thin light roof fascia projecting over the walls on the N end. The Google 3D view
  from the W shows the roof edge as a straight band over a recessed sawtooth. In pano A the brown steps read about twice
  as wide relative to the panels as in `panoA.png`, which fits the deeper teeth.
- **Fix** (`facades.py`, roof slab and coping unchanged, so the lidar fit and IoU do not move):
  - `W_SET = 0.40`: sawtooth tips at w = −0.40, recess at −0.40 − D.
  - Depth per face: `D_SAW = 1.10` (W wing W 1.05, court 1.25, E face 1.10; one value is fine).
  - End walls: brick at w = −0.45 (replace `OFF_E` with −0.45, the brown slot at −0.50, glass at −0.55).
  - Rooms: inset `W_SET + D_SAW` on the long edges and 0.50 on the ends and chamfers.
  - Slab: inset the band to the wall line, or better, follow the sawtooth as in defect 5.
  - The roof slab (38.00–38.62) then shows a 0.4–0.5 m overhang soffit, as in reality.
  - Re-run verify: roof median and IoU must be unchanged. Re-run `audit.py`: BURIED stays storefront-only.

**3. The strip windows sit at the wrong end of each panel.**
- **Where:** `sawtooth()`, `a0 = 0.35` (tip0) / `Pp.L − 0.35 − STRIP[2]`, which puts each strip window 0.35 m from the
  **tip**. This holds on every panel of `FACADE_W`, `FACADE_E` and `FACADE_COURT`.
- **Evidence:** Street View pano A (W face, 2022). On every panel the strip window sits next to the brown step at the
  panel's recessed (S) end, about 0.3 m from it, with ~1.2 m of blank brick toward the tip. Perspective cannot explain
  the difference: the near (tip) end is the magnified one.
- **Fix:** measure from the recessed end: `a0 = Pp.L − 0.30 − STRIP[2]` if `tip0` else `0.30`. Apply the same rule on
  the court faces after defect 1. That end is assumed for the court faces and the E face (no eye-level view).

**4. Third-floor slot windows run 0.17 m into the roof slab, and their reveal soffit z-fights with the roof soffit.**
- **Where:** every step face and both end-wall slots, third floor: `SLOT = (0.25, 2.55, 0.50)`, so the head is
  35.62 + 2.55 = **38.17** while the brick stops at `Z_RS0 = 38.00`. `skin()` clips the hole to 38.00. Its reveal
  soffit (MAT_BrickBrown, normal −Z) then lies on the roof slab's soffit (MAT_Concrete) at 38.00. `audit.py`: COPLANAR
  `M_Wing_E_Roof`×`F_facade_court` 33, ×`F_facade_e` 22; `M_Wing_W_Roof`×`F_facade_w` 24, ×`F_facade_court` 21; plus
  the N/S end slots. The window's head frame and top 0.17 m of glass are hidden inside the slab, so the window runs into
  the soffit with no head.
- **Fix:** `SLOT = (0.25, 2.25, 0.50)` (head 37.87 on the third floor, 0.13 m of brick under the slab), or clamp
  `zh = min(zf + SLOT[1], Z_RS0 − 0.12)` in both `sawtooth()` and `end_wall()`. Re-run `audit.py`: no COPLANAR hit
  between `M_Wing_*_Roof` and `MAT_BrickBrown` at z 38.00.

### LOW

**5. The column storey has one column per tooth, and the slab band follows the sawtooth.**
- **Where:** `columns()` (every second tip plus the corners, square 0.45 m at w −0.35); `M_Wing_*_Slab` (straight, full
  outline, 28.95–29.60). Render `w_close.png`, `col_w.png`.
- **Evidence:** pano A (2022). The concrete band under the brick is a run of short canted beams, one per panel, stepping
  at each tooth. Each step has a square column under the tip (about 8 visible along the N half of the W face).
- **Fix:** columns under every tip where the storey is open (keep the grade and Commons tests). Build the band as a
  0.65 m sawtooth strip on the wall line (same teeth as the panels) instead of the straight slab, or at least inset the
  slab to the tips (defect 2). These parts are visible only at the N halves, where grade is below 28.65.

**6. Concrete sills are coplanar with the brick reveal bottoms (2 cm strips).**
- **Where:** every strip window: sill box top at `za` over w −0.02…0.06 against the brick reveal floor at `za`, w
  −0.12…0. `audit.py`: `F_facade_court`×`F_window_detail` 40, `F_facade_w` 30, `F_facade_e` 22 (z 30.67 / 33.67 /
  36.67).
- **Fix:** start the sill at w = 0.0 (box w 0.0…0.06) or lift its top to `za + 0.005`.

**7. The proud end-wall skins are open at the top, bottom and sides (0.10 m slot).**
- **Where:** `end_wall()` skins at w = +0.10 on `F_facade_n` / `F_facade_s`. Nothing closes the band between them and
  the Rooms/Roof faces at w = 0, so from above or below you look into a 10 cm slot.
- **Fix:** defect 2 removes it (the skin moves under the overhang). Otherwise cap it with `rect_z` at Z_SLAB1 / Z_RS0 and
  `rect_a` at both ends.

**8. End-wall slot glass is 1 cm in front of an opaque wall.**
- **Where:** `end_wall()` windows at w = 0.01 against `M_Wing_*_Rooms` at w = 0 (`audit.py` COPLANAR
  `M_Wing_E_Rooms`×`F_facade_n` GlassDark at 298.7, −611.2). Depth fighting is likely beyond ~100 m.
- **Fix:** with defect 2 the glass sits 0.10 m inside the brick and the Rooms end face goes 0.05 m further in. Keep at
  least 3 cm between glass and the wall behind.

**9. Roof colour.** Google shows light grey-tan pavers in a grid. `MAT_RoofMembrane` (0.42) is darker. It is shared
across heroes, so make no change here. If wanted, a new `MAT_RoofPavers` (≈ 0.62, 0.60, 0.55) would be a 9th material,
which `model-pack.mjs` would merge into a shared opaque mesh.

**10. Commons, deck and S ends are assumptions.** The Commons storefront, the N double door (u 285.3, v −608.3), the
deck guard rail, the link's glazed front and doors, and the S-end slots all lack an image (Street View stops at 2022,
and the S ends are under canopy). Record them as assumed in the manifest `note`. The deck itself is lidar-true (29.62).

**11. A few world-axis false positives in `audit.txt`.** These are the W×E `M_Wing_*_Slab` / `_Roof` coplanar hits, and
the coping's outer face overlapping the roof-slab side by 2 cm (same material). Also the `M_Wing_*_Core` / `_Rooms`
negative or odd volumes: those prisms are open by design (caps hidden in the slab and roof prisms). No fix needed.

**12. Site items (landscape / integrate, not this hero):**
- **Tree clash (task notes):** after integration, run `uv run --project pipeline python pipeline/tree_hero_clash.py
  --hero hamerschlag_house --fix`, then `uv run python build_landscape.py` in `pipeline/`. Re-check to 0 unresolved and
  commit the tree fix. It cannot run before `public/models/hamerschlag_house.glb` and the manifest exist. Expect clashes
  under the canopy that overhangs the E wing's E edge for v < −642 and its roof at u 304.5–305.2 (NOTES), and at both S
  ends.
- The shrub mass W of the W wing (u 259–263.6, v −625…−641; world ≈ 535–540, −418…−430), the steps/landing E of the
  deck (u 307–311, v −609…−618), the path and steps between Scobell and Hamerschlag, and a 2.7 m object in the
  courtyard at u 281.5, v −649 (world ≈ 564.4, −427.2: steps, a wall or a shed).

## Notes for the export lane

- **Verify gate:** keep `--accept-iou` with the existing reason (or the counted version above). Do not touch the roof
  slab, coping or units: they are on the points.
- **Fix order:**
  1. Defects 2 and 1 together in `sawtooth()` / `end_wall()` / the massing split: setback, depth and per-face step
     direction.
  2. Defects 3 and 4 (window placement, slot head).
  3. Optionally 5 and 6.
  4. Re-run `facades.py`, then `verify --accept-iou …`, `stats`, `export`, `pack`.
- **Re-check:**
  - `renders/review/audit.py`: BURIED storefront-only, and no `M_Wing_*_Roof` × BrickBrown coplanar hits at 38.00.
  - `saw_lidar.py` is a probe of the lidar, not the model. Instead, compare the new tip and recess positions to its
    table.
  - Re-render `panoA`, `deck`, `court`, `w_close` and `e_face` with `multi.py … --eevee <views>` inside the render lock.
    `panoA` should show wider brown steps, the strip windows next to them, and a visible roof overhang.
- **Budgets:** ample (11.3k / 60k tris, collider 8.5k / 16k). Defect 5 adds about 20 columns and a sawtooth band
  (< 1k tris). Do not add materials beyond the 8.
- **Manifest `note`:** the court-face windows and the E face are lidar-oriented but unseen. Also unseen: the 2024
  Commons storefront, door and rail, the link front, and the S-end slots (assumed).
- **Integrate:** the tree-clash fix in defect 12.

## Fixes after review

Export pass, 2026-12-03. All the fixes are in `src/facades.py`, which is still re-runnable: it re-execs `massing.py`,
rebuilds every facade collection, sets box UVs and saves. The roof slab, coping and roof units are untouched, so the
lidar fit is identical: roof median 0.02 m, p95 0.12, IoU tolerant 0.7688 (waived, with the reviewer's counted reason).

| # | Fix |
|---|---|
| 1 | `FACES` gives each long face its own step direction. W and E faces turn their steps N; both court faces turn them S, so the panels recede going N. The windows and columns follow. |
| 2 | Every wall now stands behind the roof edge, and the roof slab overhangs it. Sawtooth tips and depths per face, from `saw_lidar.py`: W 0.42 / 1.05, W court 0.24 / 1.25, E court 0.40 / 1.20, E 0.46 / 1.10. End walls and chamfers sit at 0.50 (`END_SET`): brick at the wall line, the brown slot 0.06 behind it, glass 0.14 behind it. `M_Wing_*_Rooms` sits 0.30 behind the deepest wall line. |
| 3 | Each strip window is 0.30 m from its panel's recessed end, next to the step. |
| 4 | `zslot()` caps the slot head at `Z_RS0 − 0.13`, so the third floor ends at 37.87. `skin()` now emits no reveal soffit or floor for a hole that reaches the slab or the roof slab, which removes the full-height end slot's soffit at 38.00. |
| 5 | Columns: one per tooth tip, on the panel side, where the storey is open. The slab band `M_Wing_*_Slab` is now a prism of the sawtooth wall outline (28.95–29.60), with a closed soffit. |
| 6 | The sill box starts at w 0 and its top is at `za + 0.005`, so it no longer overlaps the reveal floor. |
| 7, 8 | Solved by fix 2: the end skins are on the wall line under the overhang, and the glass is 0.16 m in front of the Rooms face. |
| new | Link infill: `M_Link_Ext_W` / `M_Link_Ext_E` (29.0 to 34.04) carry the link roof in to the recessed court walls. `link_front()` glazes their N faces, and the link's S wall and fascia run from wall to wall. Without them, the setback would leave an open slot between the link and each wing. |
| 9, 10, 12 | Not changed: the material is shared, the parts are assumed, and the site items belong elsewhere. They are recorded in the manifest `note`. The tree-clash fix (12) is for the integrate step. |

Re-check:
- `renders/review/audit.py` was re-run, with output in `renders/review/audit_after_fix.txt`; `lidar_only.json` was left as the review wrote it.
  - BURIED is still storefront and core glazing only (max 0.41 m below the DEM, by design).
  - There are no Roof × BrickBrown coplanar hits at 38.00, and the sill hits fell from 40/30/22 to 5–10 hits that are only edge contacts.
  - All 12 massing prisms are closed except the open-by-design Core and Rooms prisms.
- Renders (EEVEE, held under the render lock) are in `renders/export/`: `panoA`, `deck`, `court`, `w_close`, `e_face` and `obl135`. They show:
  - the roof overhang on every face;
  - wider brown steps, with the strip windows next to them;
  - the court steps facing S.
- `hero.mjs stats`: 11,294 tris, 8 materials, SHADOW 518 / 3,000, COLLIDER 8,552 / 16,000 (not collapsed).
- `hero.mjs export` and `pack --glass-id`: `public/models/hamerschlag_house.glb`, 364.6 kB, 8 meshes / 8 primitives, ok.
