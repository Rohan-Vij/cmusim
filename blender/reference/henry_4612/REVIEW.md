# 4612 Henry St.: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model. I only reviewed it and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification. Adapted from
  the Boss House review, with the grid origin added. Output in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders (top, 8 obliques at 30 m out / 32 m up, 11 eye-level views).
- `sv_match.py`: model renders from the Street View pano positions (lat/lon converted to the local tmerc frame).
- `wall_returns.py`: raw lidar extents per strip, and the wall-face returns (python, reads `ref.json`).
- `door_probe.py`: the faces in the front entrance opening.
- `verify_review.json` and `stats_review.json`: my re-runs of `hero.py verify` (no waiver) and `stats`.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `henry_4612`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: origin
(−245.064, 131.335), rotated 4.96°. +u = E (Zebina Way), +v = N (Henry St); h = Z − 6.60.
Model: `HENRY_4612` in `blender/henry_4612.blend`, built by `src/massing.py` and `src/facades.py`. It has 24 mesh
objects, 6,698 tris, 11 materials and 2 signs (`SIGN_1` "B\nO\nO\nK\nS", `SIGN_2` "4612").

Evidence used:
- `hero.py verify` and `stats`, re-run. Both are identical to the facade pass (the verify gate fails only on the
  waived IoU).
- `audit.py`: 5 massing volumes, 0 non-manifold edges, all with positive volume. 0 degenerate faces. 0 buried glass
  faces. The coplanar list is under defect 5.
- Raw lidar (`ref.json` points) with `wall_returns.py`.
- Google Maps, Dec 2026. Viewed only; nothing was saved or traced.
  - Street View Nov 2024, pano `6Hh7qyQp7shX-WnJcf_mdw` (4611 Henry St), headings 185/186, fov 90 and 45: the N front.
  - Street View Nov 2024, pano `tm99ljbyKJsK5qZkc6QzeQ` (Henry St at Zebina Way), heading 230/235, pitch 8/35: the E
    gable and the rake.
  - Street View Nov 2024, pano `oNHbHq2-uvP1mKDS43s1xw`, heading 135: the W gable, the stair and the porch.
  - Street View Nov 2020, panos `tRit7Db_rArY_82psVxFDQ` (heading 300) and `O7RUa_1Z6vzTMUImc-D7-Q` (heading 320) on
    Zebina Way: the rear wing S and E faces.
  - Satellite top-down, close. The 3D mesh is too coarse here to judge roof shapes, so I used the lidar instead.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 3 | **Roof and heights:** excellent. Planes fit to 0.03 m, N eave h 6.96–7.18 in the raw points against 6.92–7.07 modelled, ridge 10.22–10.30, chimney tops 9.45 / 11.00 against returns 9.29–9.54 / 10.84–11.06, 0 model-only cells. **Walls:** the massing walls sit on the lidar *roof edge*. 54 wall-face returns on the Henry St front (h 2.9–5.4, u 1.9–8.9) put the real N wall at **v 14.95** (p25–p75 14.88–15.00). The modelled siding face is at 15.48. On top of that, the facade pass extends eave and rake overhangs 0.20–0.22 m *past* the lidar edge (defect 1). |
| Massing | 4 | Side-gabled main block, a two-storey rear wing with the N–S cross gable and the E shed, two chimneys, and the open two-level porch on the W. All of these match the lidar profiles, the satellite top-down (N chimney NW with two flues, S chimney mid-length at the S eave) and Street View. One point is lost for the wall lines (defect 1). |
| N front (Henry St) | 4 | Bay for bay it matches the 2024 Street View: 3 upper windows, the entrance in the E bay with the two ground windows W of it directly under the upper ones, cream casings and frieze, the metal awning frame, the stoop with black rails, and the chimney seen above the W half. The vertical rhythm matches within 2 % (gap ratios 0.52 / 0.50 in both). The number board and the door leaf are a little off (defect 3). |
| E gable (Zebina Way) | 5 | Street View at pitch 35: blank clapboard on both floors, one attic window just under the apex, Italianate brackets at both eave corners and mid-rake on both slopes, a cream rake soffit. Rear-wing E windows: an upper one near the junction, plus one upper and one lower further S. All as modelled. |
| W gable + porch | 4 | Street View heading 135: the NW downspout, the attic window, two upper windows, and the stair rising S along the W wall to the open deck under the porch roof, as modelled. The W ground floor is hidden by bushes and the picket fence. The porch deck extent and the two porch doors are assumed (NOTES). |
| Rear wing S face | 3 | The cross gable with its small window, the white downspout at the gable/shed junction, the teal door and the black-on-white vertical BOOKS panel are all present. In both 2020 panos, though, the panel sits **right against the door's E casing and ~0.15 m inside the SE corner**. The model leaves a 1.5 m gap to the door and 0.95 m to the corner (defect 2). |
| Roofs | 4 | Shingle main roof, grey low roofs on the rear wing and porch, ridge cap, cream fascia and soffits, brick chimneys with caps. The overhangs run past the lidar edge (defect 1). Two white plumbing vents (top-down) are missing (defect 6). |
| Ground contact | 4 | Every skin is buried 0.33–0.80 m and the stoop 0.26–0.47 m. The porch posts are buried 0.09–0.11 m. The porch stair's bottom (`F_Porch_detail`) sits at exactly 0.00 m on the DEM (defect 7). No floating or buried doors. The front door sill is on the stoop landing; the rear door is on the base band. |
| Model quality (web) | 4 | 6,698 / 60k tris. Glass naming ok (`MAT_Glass`, the only material not back-face culled). SHADOW 76 / 3,000, COLLIDER 3,435 / 16,000. The 11 materials are above the 8-mesh cap, but `model-pack.mjs` regroups them (the biggest opaque materials keep their own mesh, glass shares one, the rest share one). Both `SIGN_` panels have `text`, `cm_collide = 0`, and 10 tris each. Some minor coplanar overlaps remain (defects 4, 5). |

## Lidar metrics

`hero.py verify henry_4612`, re-run 2026-12-11 (no waiver) and identical to the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.143 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.279 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.129 m | (DSM max-of-cell on 31° slopes; raw points sit on the planes, NOTES `fit.py`) |
| iou_lidar (raw) | 0.6284 | |
| iou_lidar_tolerant | **0.7548** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.811 | |
| cells lidar-only > 1 m | 64 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 17.65 / 17.41 | the N chimney cap, 0.24 m above the DSM max (the 1 m DSM misses the 0.55 m-wide stack top) |

My classification of the 64 lidar-only cells (`audit.py`). All are in the 6 m ring and none is inside OSM.

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 35 | tree crowns W and SW of the porch and the rear wing |
| solid > 4 m | 17 | 9 are a domed surface at u −4.9…−3.5, v 0…5. On the 1 m p50 map it peaks at h 10.1 and falls off to 6–8 on every side: a crown in the side yard, not the neighbour's eave (way/173057992 ends at v 10.1). 8 are at u −3.1…−0.3, v −5.1…−1.0, h 6.6–8.5, crowns SW of the rear wing (Street View 2020 shows the tree there). |
| low (< 4 m) | 7 | across Zebina Way on the INI lot (u 12.7–14.9, v −4.5…−2.5, h 2.6–3.7: cars / the bin enclosure), plus one on Henry St (u 13.7, v 18.5) |
| DSM only | 5 | interpolation under the crowns |

None of these cells is house structure, so **the waiver is fair**. The NOTES/verify.json reason calls 7 cells
"neighbour eave smear". I read those as a crown (see above); the conclusion is the same. A reason for the export lane:
"64 lidar-only cells, none 4612 Henry structure (renders/review/audit.py): 35 multi-return tree crowns W/SW of the
porch and rear wing; 17 solid crown cells (a domed crown peaking at h 10.1 in the W side yard, crowns SW of the rear
wing); 7 low cells across Zebina Way (cars, enclosure) and on Henry St; 5 DSM-only; 0 model-only cells".

## Prioritized defects

There are no HIGH defects. Nothing floats or is buried, the roof is on the points, and the budgets pass.

### MEDIUM

**1. The walls stand on the lidar roof edge, and the overhangs then go past it. The front wall is ~0.5 m proud.**
- **Where:**
  - `M_Main` N face at v 15.40. `F_N_skin` face at v 15.48, `F_N_detail` out to 15.77, and `F_Entry`/the stoop measured
    from that line.
  - `F_Roof_detail` overhang slabs: N eave out to v 15.65, E rake to u 10.08, W rake to u 0.78. Rear wing and porch
    edges to v −0.51 and u −0.88.
  - `facades.py` line 76: `OH_N, OH_R, OH_S, OH_RR = 0.22, 0.20, 0.22, 0.18`. `massing.py` line 45:
    `MAIN_N = 15.40`, `MAIN_W = 0.98`, `MAIN_E = 9.85`.
- **Evidence:** `wall_returns.py`.
  - 54 returns at h 2.5–6.3 in front of the N wall (u 1.9–8.9) cluster at **v 14.95**: p5 14.80, p25 14.88, p75 15.00,
    p95 15.13. They span h 2.9–5.4 across five bays, so they are the clapboard wall face, not shrubs (the shrubs are at
    h 1.8–2.3).
  - The roof returns end at v 15.25–15.40 (h 6.96–7.18). The real box cornice therefore overhangs ~0.35–0.45 m, which
    Street View confirms (deep cream cornice with corner brackets).
  - The model has the wall at the cornice edge and then adds another 0.22 m of eave, so the modelled roof edge is
    ~0.25 m beyond the lidar edge and the wall face is ~0.53 m beyond the measured wall.
  - No wall returns were found on the gables. The lidar roof extents are W u 0.96–1.14 and E 9.55–9.85, and Street
    View shows a boxed rake with brackets (~0.2–0.3 m), so the gable walls are probably ~0.2 m inside 0.98 / 9.85 as
    well.
  - Street View agrees: in the 2024 front pano (fov 45) the facade's width-to-height ratio (corner to corner over
    soffit to door sill) is 1.21. The model's is 1.50 (9.03 m of skin over 5.9 m). The facade pass also hit this
    ("door 2.4 m / eave 7.9 m") and shrank the window widths by 0.815 to compensate. Too-wide walls account for part
    of that.
  - None of this shows in `verify` (tolerant IoU, 0 model-only cells beyond 1 m), because the error is below the
    1 m tolerance.
- **Fix (in `massing.py` and `facades.py`, roof planes unchanged):**
  - Move the main N wall to **v 14.95** and keep the roof slabs running out to the lidar edge (v 15.35). That gives
    `OH_N` ≈ 0.40, with its outer edge at the lidar edge, not beyond it.
  - Inset the gable walls by the rake overhang (W 0.98 → ~1.18, E 9.85 → ~9.65), and let the rake slabs end at 0.98 /
    9.85.
  - For the rear wing and porch roofs, either set `OH_S` and `OH_RR` so the outer edge stays on the lidar line (v −0.30,
    u −0.70 / 9.75), or inset those walls the same way.
  - Move the entry (`F_Entry`, stoop, rails, awning frame), the N windows, `SIGN_2` and the NW downspout with the wall.
    Keep the stoop's street end where it is (v 17.72), so the landing grows by 0.5 m, or keep the 4 + 1 risers and
    end the stoop at v ~17.2.
  - Re-run `verify`: the roof stats must not change, and the tolerant IoU barely will.
  - Re-run `wall_returns.py`: the N skin face should sit within ±0.08 of 14.95.

**2. Rear wing S face: the BOOKS panel and the door are spread out; in reality they are packed against the SE corner.**
- **Where:**
  - `SIGN_1` at u 8.15–8.80 (0.95 m inside the SE corner u 9.75).
  - The teal door (`F_RS_skin` / `F_RS_detail`, `MAT_DoorGreen`) at u 5.75–6.65, and the white downspout at u 5.42, all
    on the S face v −0.30.
  - `facades.py` `facade_s()`, lines 546–549.
  - Renders: `renders/review/s_rear.png` and `sv_rear.png`.
- **Evidence:**
  - Pano `O7RUa_1Z6vzTMUImc-D7-Q`, heading 320, where the S face is seen ~20° off square. Left to right: the downspout
    hangs at the cross-gable/shed junction, then ~0.3 m of siding, the door (35 px), then the BOOKS panel *touching* the
    door's E casing (30 px), then ~10 px of siding and the SE corner board.
  - Pano `tRit7Db_rArY_82psVxFDQ`, heading 300, closer: the same sequence. The panel's W edge meets the door casing,
    and its E edge is ~0.15 m from the corner board.
  - In the model's render from the same spot (`sv_rear.png`), the cross-gable apex and the S chimney land where they
    do in Street View (0.27 vs 0.24, and 0.41–0.55 vs 0.41–0.52 of the face width). So the camera matches, and only
    the door/panel group is misplaced: 1.5 m door-to-panel and 0.95 m panel-to-corner, against ~0 and ~0.15 m.
  - The panel's height and its bottom (about 2/3 of the way up the door) match.
- **Fix:**
  - Anchor the group on the SE corner: panel E edge at u ≈ 9.55 (0.2 m inside 9.75, clear of the corner board), panel
    width ~0.7 m (u 8.85–9.55).
  - Door casing E edge against the panel: door leaf ≈ u 7.85–8.75 (0.9 m).
  - Move the white downspout to the door's W side at ≈ u 7.5, *or* keep it at 5.42 if you trust the junction more.
    The two views put it at the junction, and a 4.3 m junction-to-corner distance cannot hold downspout + door +
    panel + 0.15 m as tightly as seen. So also check the door width against the panos: it may be a wider service door
    (~1.0–1.1 m).
  - Re-render `multi.py … s_rear se` and compare with heading 300 / 320 of the two panos.

### LOW

**3. Front entrance details: number board and door leaf.**
- **Where:** `SIGN_2` (u 8.20–8.70, h 3.15–3.31, *above* the transom h 2.92–3.10). The door leaf `MAT_DoorRed` (u 8.0–8.9,
  h 0.85–2.85) with glass only at h 1.55–2.70 and a kick panel.
- **Evidence:** Street View 2024 (fov 45, zoomed):
  - The transom glass is at the top of the opening, and the cream "4612" head board sits **between the transom and
    the door leaf**.
  - The leaf is a **full-light door**: glass from just under the top rail to ~0.35 m above the sill, inside a red frame.
- **Fix:**
  - Swap the two bands: put the transom glass at h ~3.10–3.30 and `SIGN_2` at ~2.88–3.06. The leaf's top stays at 2.85.
  - Make the door glass h ~1.20–2.72, u 8.10–8.80, and drop the kick panel.

**4. The door glass is stacked 5 mm in front of an uncut red leaf.**
- **Where:** `F_N_detail` `MAT_Glass` face at v 15.435 (u 8.12–8.78, h 1.55–2.70) over the `F_N_skin` `MAT_DoorRed`
  face at v 15.43 (`door_probe.py`).
- **Risk:** depth fighting at long range, and if the runtime ever draws `MAT_Glass` translucent, the red face shows
  through.
- **Fix:** cut the glass rectangle out of the red leaf face (`rect_w` with a hole), or put the glass 0.02 m *behind*
  the leaf face, as the windows do. Fold this into defect 3.

**5. Coplanar overlaps (`audit.py`).**
- Upper and attic window sills: the horizontal siding reveal face and the cream sill top share a plane at h 4.65 on N,
  W and on the rear wing (`F_N_skin`/`F_N_detail` 5 ×, `F_W_detail`/`F_W_skin` 3 ×, `F_RE_detail`/`F_RE_skin`,
  `F_RS_detail`/`F_RS_skin`). That is 0.08 m-deep cream/blue z-fighting, visible only from above (drone or swing
  views).
  - **Fix:** raise the sill top 5 mm above the reveal, or skip the reveal sill face where a sill box covers it.
- Same material, so no visible flicker:
  - the roof overhang slabs on the massing roofs (`M_Main`/`F_Roof_detail` `MAT_RoofShingle`, a 0.59 m band;
    `M_RearWing`/`M_PorchRoof`/`F_Roof_detail` `MAT_RoofMembraneGrey`);
  - `M_Main`/`M_RearWing` at u 0.98 (internal);
  - the porch post and deck faces at u −0.70 (`F_Porch` concrete/white, 0.25 × 0.12 m).
  - **Fix:** optional.

**6. No roof vents.** The close satellite top-down shows two small white plumbing vent pipes on the main roof, ~1.5 m
from the W gable and ~1 m from the E gable. Optional: two 0.1 m `MAT_TrimWhite` cylinders/boxes 0.4 m tall,
`cm_collide = 0`. Place them from the top-down (reference only).

**7. The porch stair's foot sits exactly on the DEM.** `F_Porch_detail` bottom − DEM = 0.00 m (the posts and `F_Porch`
are buried 0.09–0.11). If the runtime terrain is a few cm lower than the bilinear DEM, the bottom stringer will float.
- **Fix:** extend the stringers and bottom tread down to DEM − 0.05.

**8. Assumed, not seen (no change; say so in the manifest `note`):**
- the W gable's ground floor (bushes and fence);
- the rear wing S face W of the door below the small window (a car in 2020);
- the porch deck extent and the two porch doors;
- the rear-wing window sizes.

The BOOKS panel is from Nov 2020 imagery only.

**9. Integrate / site items (shared files, not this lane):**
- `data/signs.json` styles for `SIGN_1` (black `sans-bold` on the white panel) and `SIGN_2` (dark numerals on cream), as
  NOTES says. Without them the default light lettering is invisible on these light panels.
- `tree_hero_clash.py --hero henry_4612`: the side-yard crown (u −5…−3, v 0…5) and the SW crowns sit right next to the
  porch and stair.
- Landscape: the clipped front shrubs (h 1.8–2.3 lidar returns), the picket fence along the W side yard, and the bushes
  along the E gable on Zebina Way.

## Notes for the export lane

- **Fix order:** defect 1 first (it moves the N facade, the entry and the overhangs), then 2, then 3 + 4 together, then
  5, 7 and optionally 6. All are in `massing.py` and `facades.py`.
  - Re-run `facades.py` (it re-runs the massing), then `verify --accept-iou "<reason above>"`, `stats`, `export` and
    `pack`.
  - Re-run `renders/review/audit.py`: no BURIED lines, all 5 massing volumes closed, no cream/blue coplanar sill
    pairs.
  - Re-run `renders/review/wall_returns.py`: the N skin should be at ~14.95.
  - Re-render with `multi.py … n_street entry s_rear se` and `sv_match.py … sv_rear sv_front` inside the render lock.
- **Budgets:** plenty of room (6.7k / 60k tris, collider 3.4k / 16k). Reuse existing materials for vents and trim: 11
  materials already regroup into 8 meshes.
- **Verify gate:** needs `--accept-iou` with the reason above. The roof median (0.143) and p95 pass; leave the roof
  planes alone.

## Fixes after review

Export lane, 2026-12-11. All fixes are scripted in `src/massing.py` and `src/facades.py`; the pre-fix scripts are kept as
`src/massing_preexport.py.bak` and `src/facades_preexport.py.bak`. Re-run with `facades.py` (it re-runs the massing).

- **Defect 1 (walls / overhangs), fixed.**
  - `massing.py`: the roof edges are now named `ROOF_W/E/N` = 0.98 / 9.85 / 15.35. The walls moved inside them:
    `MAIN_N` 14.87, `MAIN_W` 1.26 and `MAIN_E` 9.57, so the siding faces are at v 14.95 and u 1.18 / 9.65. The rear wing
    roof edges are `ROOF_S_R` −0.30 and `ROOF_E_R` 9.68 (the max raw returns, not the DSM smear). Its walls are 0.15 m
    inside them (`REAR_S` −0.15, `REAR_E` 9.53), so the wing still steps 0.04 m in from the main E wall. Roof planes are
    unchanged.
  - `facades.py`: the overhangs are derived from those lines (`OH_N` 0.48, `OH_R` 0.28, `OH_RR` 0.15), so every N, rake,
    rear-wing and porch edge ends on the lidar edge. The N eave is now a box cornice with a flat cream soffit at the
    fascia bottom (h 6.79–6.93, matching the head-on soffit of ~6.75), and it returns 0.45 m along both gables. The
    corner brackets sit under the returns. The porch's extra W slab is gone: the porch roof ends at u −0.70, with the
    posts 0.16 m inside and the deck 0.12 m inside.
  - Front features: `src/sv_front2.py` re-runs the Street View fit on the corrected corners (1.18 / 9.65 at v 14.95).
    Its K is 0.852 instead of 0.815, and the bays move to u 8.28 / 5.65 / 3.18. The entrance group (surround, door,
    `SIGN_2`, stoop, rails, awning) moves 0.16 m W to a centre of u 8.30. The stoop's street end stays at v 17.72, so
    the landing is now 1.65 m deep.
  - Check: the `F_N_skin` siding face is at v 14.95 (`audit_after_fix.txt`), the roof stats are unchanged (median
    0.143, p95 0.279), and there are 0 model-only cells.
- **Defect 2 (rear S face), fixed.** The group is anchored on the SE corner: the panel is at u 8.70–9.35, 0.15 m inside
  the corner board. The door leaf is at u 7.67–8.57, with its E casing against the panel frame. The white downspout is at
  u 7.33, about 0.25 m W of the casing, as the panos show, and runs up to the fascia. `renders/export/s_rear.png`,
  `se.png`.
- **Defects 3 + 4 (entrance), fixed.** The transom is at h 3.10–3.30 and `SIGN_2` at 2.88–3.06, between the transom and
  the leaf. The leaf is a full-light door: a red frame around glass at h 1.20–2.72, u 8.10–8.80 (before the shift). The
  glass sits in a hole cut in the red face, so nothing is stacked. The kick panel is gone and the knob is on the stile.
  `renders/export/entry.png`.
- **Defect 5 (sill flicker), fixed.** The sill tops are 10 mm over the reveal, and the sill box starts 0.02 m behind the
  skin. The audit re-run shows no cream/blue sill pairs. The remaining COPLANAR lines are same-material overlaps (roof
  slabs over the massing roofs, `M_Main`/`M_RearWing` at the W wall, porch rails) or bbox false positives of
  adjacent faces (the fascia top next to the slab top, the downspout below the fascia). I checked them with a probe.
- **Defect 6 (vents), added.** There are two `MAT_TrimWhite` pipes (0.10 m, 0.40 m above the roof, `cm_collide` 0) at
  u 2.48 and 8.85 on the S slope at v 7.6. The slope is assumed.
- **Defect 7 (stair foot), fixed.** The stringers and newel go down to 0.05 m below the lowest DEM under the foot
  (h 0.12). `F_Porch` bottom − DEM is now −0.11…−0.09.
- **Defect 8:** recorded in the manifest note. **Defect 9:** left for the integrate step (listed in the manifest note).
- `renders/review/audit.py` re-run: `renders/review/audit_after_fix.txt` (this also rewrote
  `renders/review/lidar_only.json`). All 5 massing volumes are closed, with 0 buried glass. The lidar-only cells are
  69: 39 multi-return crowns, 17 solid crowns, 8 low and 5 DSM-only. Five more cells fall outside the dilated model
  mask because the overhangs no longer run past the lidar edge. None of them is house structure.
- `hero.mjs verify --accept-iou` (69-cell reason): roof median 0.143, p95 0.279, tolerant IoU 0.7356, iou_osm 0.869,
  0 model-only cells, ok. `stats`: 6,620 tris, 11 materials, SHADOW 76, COLLIDER 3,567 (no collapse). The export and
  `pack --glass-id` give `public/models/henry_4612.glb`: 214.6 kB, 8 meshes / 11 primitives, 6,600 tris, pack ok.
- Renders (WORKBENCH, inside the render lock): `renders/export/` n_street, entry, s_rear, se, ne, nw, porch, top,
  sv_rear, sv_front.
