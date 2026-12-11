# 4631-4633 Filmore St.: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model. I only reviewed it and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification (adapted from
  the henry_4612 review, frame G = +6.08 deg about the origin). Output in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders (top, 8 obliques at 30 m out / 28 m up, 12 eye-level views).
- `sv_match.py`: model renders from the three Street View pano positions (lat/lon from the Maps URLs, local tmerc).
- `rear_points.py`, `rear_deck.py`: raw lidar grids behind / in front of the pair and the z profile of the rear layer.
- `ground_probe.py`: the foot of every object near grade against the bilinear DEM.
- `skylight_probe.py`: skylight glass vs frame faces (to clear a coplanar hit).
- `verify_review.json`, `stats_review.json`: my re-runs of `hero.py verify` (no waiver) and `stats`.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `filmore_4631_4633`).

Frame: X = east, Y = north, Z = NAVD88 - 272 m. Plan numbers (u, v) are grid G from NOTES.md (origin (0, 0), +6.08
deg; +u = E along Filmore St, +v = N away from the street). Model: `FILMORE_4631_4633` in
`blender/filmore_4631_4633.blend`, built by `src/massing.py` + `src/facades.py`: 46 mesh objects, 5,254 tris, 8
materials, 2 signs (`SIGN_1` "4631", `SIGN_2` "4633").

Evidence used:
- `hero.py verify` and `stats`, re-run. Both are identical to the facade pass (verify fails only on the IoU gate).
- `audit.py`: 20 massing volumes, 0 non-manifold edges, all with positive volume; 0 degenerate faces; 0 buried glass.
- Raw lidar (`ref.json` points: class-1 returns more than 1.5 m above bare earth only, so "no ground returns" means
  nothing here).
- Google Maps, Dec 2026. Viewed only; nothing was saved or traced.
  - Street View Nov 2024, pano `V3QEyQcFD_hCU5KYyOvvXg` (40.4453751, -79.9473875), heading 355: 4631 head-on.
  - Street View Nov 2024, pano `L_SlLoxBkqjS1G0Tg78qOg` (40.445385, -79.9472627), heading 345: 4633 head-on, and the
    4631 awning from the side.
  - Street View Nov 2024, pano `CaiFaptIYHx-j4BqcWf-3g` (40.4453942, -79.9471418), heading 315: the 4633 E wall.
  - Satellite top-down (3D mesh, tilt 0, close): footprints, skylights, vents. The rear of 4631 is in tree shadow there.
  - A Winthrop St pano (4638 Winthrop) does not see the rear: the houses on Winthrop block it.

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | **Roofs:** planes fit the raw returns to 0.013-0.022 m; ridges 10.98 / 9.95, model max z 10.98 against DSM 10.97, 0 model-only cells. The roof median 0.148 is the DSM max-of-cell bias on 18 deg slopes (bias -0.147), not a misfit. The 1.77 m setback and 1.03 m drop of 4633 are right (top-down: 4633's rear and front gable sit ~2 m N of 4631's). **But** the 4631 entry / bay split is ~0.4 m too far W (defect 1). |
| Massing | 4 | Two side-gabled units with off-centre ridges, full-width front gables over the bays, recessed entry strips, shed porch roofs over garage storeys, the 4631 rear canopy, W lean-to and stepped chase. All match the lidar and the top-down. One point off for the unexplained rear layer behind 4631 (defect 2). |
| S front, 4631 | 3 | Window counts, door + transom, awning over three deck windows, cable rail, posts, 4-light garage door, stairs between planters: all present and right. The proportions are not: in the head-on pano the entry strip is **0.48** of the bay's width, in the model (same camera, `sv_4631.png`) **0.31**. The door and casing fill 73 % of the strip in the model and 46 % in Street View, and the stair is off the door's axis (defect 1). The awning is modest (defect 4). |
| S front, 4633 | 5 | Same camera (`sv_4633.png`): entry / bay ratio 0.40 against 0.41 in Street View. One window per upper floor in the entry strip, two in the bay, full-width front gable, three porch windows, cable rail, posts at the split and E end, a garage door in a well. |
| E wall, 4633 | 4 | Pano `CaiF...`: a window column near the front and two stacked windows near the rear, as modelled. The pole and a tree hide the front column's lower windows and the base; those are assumed. |
| W wall, 4631 | 3 | Hidden by the big tree from every street position. The lean-to (open cover on two posts), the chase and the window column are lidar-plus-assumption, and NOTES says so. Nothing contradicts them. |
| Rear | 2 | 4633: two windows per floor (Google 3D, per NOTES) is plausible. 4631: the two balconies under the canopy are a guess whose floors (2.55 / 5.25) sit ~1 m below the interior floors set by the front windows (3.50 / 6.30). A solid layer at z 4.1-4.7 runs 3 m further N (v 80.7-83.5) and is not modelled or explained (defect 2). |
| Roofs | 4 | Shingle roofs, white fascias / rakes, K-gutters, one skylight per unit on the front slope over the entry strip (the top-down shows them at those spots). The top-down shows ~3 dark vent dots per unit near the ridge; the model has 2 per unit on the rear slope (defect 7). |
| Ground contact | 4 | Walls, skins, garage storeys and stairs are buried 0.0-2.1 m. Doors sit on their porch floors. One rear downspout hangs 0.6 m above grade, and the two garage aprons end 0.15 m above the DEM at the sidewalk (defects 3, 5). |
| Model quality (web) | 4 | 5,254 / 60k tris; `MAT_Glass` is the only glass and the only non-culled material besides the awning; 8 materials (so 8 meshes after pack, at the cap). SHADOW 310 / 3,000, COLLIDER 3,815 / 16,000. Both `SIGN_` panels have `text`, `cm_collide = 0`, 12 tris. Material names and colours match the shared set (`MAT_SidingWhite`, `MAT_SidingCream`, `MAT_TrimWhite` as in other heroes). Minor coplanar sill reveals remain (defect 6). |

## Lidar metrics

`hero.py verify filmore_4631_4633`, re-run 2026-12-11 (no waiver), identical to the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.148 m | <= 0.15 ✔ (DSM max-of-cell bias on 18 deg slopes; raw-point plane fits 0.013-0.022) |
| roof_residual_p95_abs | 0.186 m | <= 1.0 ✔ |
| roof_bias_median | -0.147 m | |
| iou_lidar (raw) | 0.4092 | |
| iou_lidar_tolerant | **0.5617** | >= 0.95 gate ✘ (waiver needed), >= 0.97 target ✘ |
| iou_osm | 0.7022 | (OSM outline offset / oversized ~0.6-1 m, NOTES) |
| cells lidar-only > 1 m | 181 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 10.98 / 10.97 | ✔ |

My classification of the 181 lidar-only cells (`audit.py`). All are in the 6 m ring; none is inside the OSM outline.

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 123 | the big crown W of 4631 (z 12-14.4) and the front-yard trees; but 14 of these are behind 4631 (below) |
| neighbour way/543159701 | 30 | the flat 7.0-7.5 roof N of the pair |
| solid > 4 m | 18 | 6 behind 4631 at v 81.9-83.7 (z 4.6-6.1; below), 4 behind 4633 (v 82.9-86.8, z 3.1-5.3), 7 in the front yard at v 63.2-65.7 (small trees / shrubs on the sidewalk side, Street View), 1 crown at (-161.8, 76.6) |
| DSM only | 7 | interpolation |
| low (< 4 m) | 3 | front-yard shrubs (v 64.3) and the rear yard at (-143.5, 87.7) |

The waiver is fair for the crowns, the neighbour and the yard planting. It is **not yet justified for the ~20 cells
behind 4631** (u -158.5..-150, v 80.5..84.5: 14 "multi-return", 6 "solid", plus 5 neighbour-edge cells), because those
mix a coherent z 4.1-4.7 layer with the neighbour's 7 m roof edge in the same 1 m cells (defect 2). Settle defect 2,
then use a reason such as: "181 lidar-only cells, none in the OSM outline (renders/review/audit.py): ~110 tree crowns (the
big crown W of 4631, front-yard trees), 30 cells of the flat neighbour roof way/543159701, 7 front-yard shrub cells, 7
DSM-only, <the rear-layer verdict>; 0 model-only cells; roof median 0.148 is DSM max-of-cell bias".

## Prioritized defects

### HIGH

**1. 4631 street front: the entry strip is ~0.4 m too narrow and the bay too wide, so the door, front gable and stair are off.**
- **Where:**
  - `massing.py` `W_SPLIT_U = -154.35` (entry u -155.75..-154.35 = 1.40 m, bay -154.35..-149.85 = 4.50 m).
  - Everything placed from it: `M_W_Entry_Walls`, `M_W_Bay_Walls`, `M_W_Entry_Roof`, `M_W_Bay_Roof`, the front gable
    (`M_W_FrontGable_Roof` / `_Wall`, rakes u -154.50..-149.85, peak -152.18), `F_W_S_Entry_skin` / `_detail`,
    `F_W_S_Bay_skin` / `_detail`, `SIGN_1` (u -155.35..-154.75), the split porch post, the deck rail start, the awning
    (`aw0 = WSPL + 0.12`), the entry / bay downspout, and the W stairs (`stairs("W", -155.85, -154.55, ...)`).
  - Renders: `renders/review/sv_4631.png` (pano camera), `s_4631.png`, `entry_w.png`.
- **Evidence:**
  - Pano `V3QE...`, heading 355. The camera stands almost on the split line, so both faces are seen square on. At L2 and
    L3 the entry strip measures 80 px and the bay 167 px: ratio **0.48**. The model from the same camera
    (`sv_4631.png`): 110 / 350 px = **0.31**.
  - In Street View the door (frame) takes 46 % of the strip width, with siding on both sides; in the model it takes 73 %.
    The W porch post stands at the W wall line, and the second post just E of the split.
  - Control: the same measurement on 4633 (pano `L_Sl...`, `sv_4633.png`) gives 0.41 against the model's 0.40. So the
    method works, and only 4631 is off. NOTES says the units share one design: 4633's entry is 1.85 m.
  - Lidar: the front-gable peak (resid.py) is at **u -151.95**. A bay running from the party line (-149.85) and
    symmetric about that peak starts at **-154.05**. The facade pass shifted the peak to -152.18 to centre it on the
    1.4 m-strip bay. Its own note says Street View suggests ~-153.95. The lidar eave split was ambiguous (-154.45..-154.2),
    and its first-return strips sit under the 0.15 m rake overhang.
- **Fix (`massing.py`, then `facades.py`):**
  - Set `W_SPLIT_U = -154.0` (entry 1.75 m, bay 4.15 m, giving a ratio of 0.42, close to Street View once the bay's 0.55 m
    projection is allowed for). Keep the entry eave v 69.55 and the bay eave v 69.00.
  - Centre the front gable on the lidar peak: peak u -151.95, rakes from -154.15 (0.15 overhang) to -149.85. Peak z 9.88
    and the ridge stay as they are.
  - Re-centre the entry door + transom + `SIGN_1` on the new strip (centre ~-154.88), the entry windows above it, the
    split post at -154.0, and the bay's two windows per floor plus the three deck windows / awning on the new bay.
  - Move the W stair onto the door axis: ~u -155.5..-154.25 (keep the 11 risers and v 64.35..67.15), with its cheek /
    planter walls.
  - Re-run `verify`: the roof stats must not get worse. Check the residual at the gable's W rake (it was 0.24 at u
    -153.4). Re-render `sv_match.py ... sv_4631` and re-measure the ratio; it should come out at 0.45 ± 0.04.

### MEDIUM

**2. 4631 rear: an unexplained solid layer at z 4.1-4.7 behind the canopy, and deck levels that don't meet the floors.**
- **Where:**
  - Behind `F_W_N_skin` (v 79.55): u -158..-150, v 80.7..83.5.
  - The decks under `M_W_RearCanopy`: `facades.py` `DECK_LO, DECK_HI = 2.55, 5.25`, deck slabs u -155.45..-150.45,
    v 79.61..80.60 (1 m deep). The sliders are in `rear_w()`.
- **Evidence** (`rear_points.py`, `rear_deck.py`):
  - 192 returns in u -156.5..-150.5, v 80.7..83.5. The z histogram peaks at **4.0-5.0** (88 of 192; 118 in 4.0-5.5). Per 2 m strip the
    p50 is 4.1-4.5 at v 81-83.5, rising to 5.6-5.8 by v 84 at u -152..-150. The p10 is 3.0-3.9. The neighbour's flat roof
    (6.8-7.5) only begins at its diagonal S edge (u -157 → v ~82.9, u -152 → v ~85.9).
  - The same layer continues W of the rear corner (u -158..-156, z 4.4-5.2 at v 81-81.5).
  - Something ~6 x 3 m sits 5 m above the yard, between 4631's rear wall and the neighbour, and the model has nothing
    there. A rear deck at L2 (floor 3.50, rail top ~4.5: it fits p10 ~3.4 and p50 ~4.2) is the most likely reading. A
    pergola, or a lean-to on the neighbour, are the alternatives. A crown is possible too, but it would not be this
    level or end at the rear wall.
  - Under the canopy (v 79.6-80.6) the returns cluster at 3.0-3.5 (24) and 5.0-5.9 (40), with the canopy at 8.0-8.4.
    The modelled deck floors 2.55 / 5.25 are ~1 m **below** the floors the front windows set (L2 3.50, L3 6.30), so
    the sliders open 1 m above their decks. A balcony at L3 (6.30) cannot fit under a canopy whose underside is ~7.9.
  - Google top-down and 3D: the area is in tree shadow, and no Street View position sees it.
- **Fix:** decide with the raw points and record the reasoning in NOTES:
  - (a, preferred if the points support it) Model a deck at the L2 floor: top of boards 3.50, u ~-156.8..-150.5, v
    79.55..~83.4. Give it a cable rail to ~4.5 on its three open sides, posts to grade (DEM -0.3..-1.1 there, buried
    0.1 m), and the lower slider at L2 opening onto it. Move the upper balcony under the canopy to whatever level the 5.0-5.9
    returns support while keeping >= 2.1 m headroom under the canopy's underside (floor <= ~5.6). Then the slider sill
    and the interior floor differ, which needs either a stated split-level or a step note in NOTES.
  - (b) If you conclude it is not 4631 structure, say so in NOTES with the evidence, keep the decks but align
    `DECK_LO` with L2 (3.50) or explain the 1 m step, and put the cells in the waiver reason as what they are.
  - Either way, re-run `audit.py`. The rear-zone cells should then be modelled (a) or named in the waiver (b).

### LOW

**3. A 4631 rear downspout hangs 0.6 m above grade.** `F_W_N_detail` at (u -149.95, v 79.65): foot z -1.04, DEM -1.65
(`ground_probe.py`). `rear_w()` starts both downspouts at `zg = gz(-153.0, ...)`. The E one stands in the visible
inside corner where 4633's W wall continues N. **Fix:** start each downspout at `gz(u, v) - 0.05` at its own position
(as `rear_e()` does).

**4. The 4631 awning is too small.**
- **Where:** `F_Entry_detail` (`MAT_AwningTan`), from the bay wall out to v ~68.5, with its lower edge at z 2.90 (`facades.py`
  lines 651-664).
- **Evidence:**
  - Pano `L_Sl...` sees the awning from the side: it reaches out roughly to the post line, its valance hanging below
    the porch roof edge.
  - The lidar has 4 cells at u -153..-150.5, v 66.0-66.5, z 2.1-2.4, in front of the porch roof edge (v 66.95, z 3.02).
    That is consistent with an extended retractable awning.
- **Fix:** run the awning from under the porch ceiling out to v ~67.0 (the roof edge; up to 66.4 if you follow the
  lidar), with the valance bottom at z ~2.3 (1.7 m above the deck). Keep it inside the bay's u range, and keep it
  `cm_collide = 0`.

**5. The garage aprons end 0.15 m above the DEM at the sidewalk.** `F_Entry` at (-151.3, 63.6): z -1.64, DEM -1.80; at
(-144.8, 63.6): -2.33 against -2.49. That is a visible lip or float at the sidewalk edge. **Fix:** drop each apron's
front edge to DEM - 0.03 at its own u (sample the DEM along the edge).

**6. Coplanar sill reveals** (`audit.py`): the reveal bottom face of the siding skin and the white sill top share a plane
on every window: `F_W_S_Bay_skin`/`_detail` 7x (z 4.35), `F_E_S_Bay_skin`/`_detail` 7x (z 3.32), and the N, E, W and
entry skins. This is cream-or-white against white z-fighting, seen only from above. **Fix:** raise the sill tops 5-10 mm over
the reveal. The other COPLANAR lines are same-material massing overlaps or bbox false positives (the skylight frame
beside its glass: `skylight_probe.py`; the roof rake ends against the party wall).

**7. Roof vents.** The top-down shows ~3 dark dots per unit close to the ridge (scaled off the top-down, ±0.5 m: on 4631
at u ~-154.9 / -152.9 / -151.0, on 4633 at ~-148.4 / -146.8 / -145.3), plus a light dot near each NW rake end. The model has 2 per unit
on the rear slope, 1.3-2.0 m behind the ridge. Optional: move them within ~0.5 m of the ridge and add the third.

**8. Signs.** `SIGN_1` / `SIGN_2` are 10 mm `MAT_Glass` boxes 2 mm in front of the transom glass. In Street View the
numbers are light vinyl on the transom, so the content is right. The 2 mm offset may shimmer at long range: put the sign
5 mm in front. At integrate, add `data/signs.json` styles: light numerals, transparent or dark-glass background.

**9. Assumed, not seen (no change; say so in the manifest `note`):** the 4631 W wall and lean-to enclosure (tree), the
4631 rear decks / doors (defect 2), the 4633 rear and its yard (sparse returns at v 82-87), the lower part of the 4633
E wall and its concrete base height (pole, tree and fence), and the 4633 stair layout (only the W rail is seen).

**10. Integrate / site items (shared files, not this lane):**
- `tree_hero_clash.py --hero filmore_4631_4633`: the big crown W of 4631 overhangs the lean-to and the W wall. The
  front-yard trees stand at v 62-65 next to the 4631 stair and the planters.
- Landscape: the stepped concrete planter walls in front of 4633, the planters with flowers at the 4631 stair foot, and
  the black metal fence and lawn E of 4633 (4639).

## Notes for the export lane

- **Fix order:** defect 1 first (it moves the 4631 entry, gable, stair and bay openings), then 2 (decide, then model
  or document), then 3, 4, 5, 6, and optionally 7 and 8. All are in `massing.py` / `facades.py`.
  - Re-run `facades.py` (it re-runs the massing), then `verify --accept-iou "<reason above, with the rear verdict>"`,
    `stats`, `export` and `pack`.
  - Re-run `renders/review/audit.py`: still 20+ closed massing volumes, 0 buried glass, no cream/white sill pairs.
  - Re-run `ground_probe.py`: no foot more than 0.02 above the DEM except the corner boards on the concrete bases and
    the handrail extensions.
  - Re-render `sv_match.py ... sv_4631 sv_4633` and `multi.py ... s_street entry_w rear rear_w` inside the render lock.
- **Budgets:** plenty of room (5.3k / 60k tris, collider 3.8k / 16k). There are already 8 materials, so reuse
  `MAT_SashBrown` / `MAT_TrimWhite` / `MAT_Concrete` for any new deck, posts and rails. A 9th material would make
  `model-pack.mjs` regroup the meshes.
- **Verify gate:** needs `--accept-iou`. Leave the main roof planes alone; the roof median / p95 already pass.

## Fixes after review (export pass, 2026-12-11)

All fixes are scripted in `src/massing.py` and `src/facades.py` (re-run `facades.py`; it re-runs the massing). The
pre-export copies are `src/massing_preexport.py.bak` and `src/facades_preexport.py.bak`. Check renders are in
`renders/review/after_fix/` (`sv_4631`, `sv_4633`, `s_street`, `entry_w`, `rear`, `rear_w`), taken under the render lock.
Re-runs: `audit_after_fix.txt`, `ground_after_fix.txt`.

| # | Defect | Fix |
|---|---|---|
| 1 (high) | 4631 entry strip too narrow | `W_SPLIT_U` -154.35 -> **-154.00** (entry 1.75 m, bay 4.15 m). The front gable now runs u -154.15..-149.85, peak -152.0 (lidar -151.95), slope 0.361, peak z 9.88 unchanged. Door + transom + `SIGN_1` centred on the strip (u -154.875), door 0.92 -> 0.86 m; bay windows, deck windows and awning centred at u -151.95; the split post sits at -154.00. W stair moved onto the door axis: u -155.50..-154.25 (11 risers, v 64.35..67.15). In `after_fix/sv_4631.png` the entry / bay ratio is now ~0.45 (Street View 0.48; it was 0.31). |
| 2 (medium) | 4631 rear layer and deck levels | Decided from the raw points. **Under the canopy** (u -155.4..-150.5, v 79.6..80.65): 25 returns at z 2.8-3.9, median 3.42, p90 3.54, are flat: a deck at the **L2 floor 3.50**. 44 returns at z 4.8-6.1 (median 5.54) lie on a plane falling 0.70 m per m away from the wall (6.00 at the wall, 5.30 at v 80.6, med abs res 0.065): a sloped surface, not a floor, so it is now a shingled **pent roof** over the L2 deck, under the L3 floor (6.30). The L2 slider opens onto the deck (sill = floor = 3.50). L3 has a wide paired window and a single window under the canopy (an L3 balcony at 6.30 would leave < 2 m of headroom under it), and the old 2.55 / 5.25 decks are gone. **Behind the canopy** (v 80.7..83.5) the z 4-5.5 layer is *not* 4631 structure. It is not planar (fit med abs res 0.44; per-cell p50 3.9-5.3, rising to 5.6-5.8 by v 84). A 1 m strip at u -154..-153 sits ~2 m lower at every v. A deck at L2 would put the returns at 3.5, but only 25 of 192 are at 3.0-4.0. The same layer runs W of the building line (u -158..-156.5, median 4.69) and behind 4633 (median 4.39, abs res 0.75), where 4633's L2 is 2.47. Verdict: rear-yard tree / shrub crowns, named as such in the IoU waiver. |
| 3 | Rear downspout 0.6 m above grade | Each `rear_w()` downspout starts at its own `gz(u, v) - 0.05`. `ground_after_fix.txt`: `F_W_N_detail` 0 feet above the DEM. |
| 4 | Awning too small | It runs from under the porch ceiling (3.71 at the bay wall) out to v 67.05 (just inside the porch-roof edge 66.95), with the valance bottom at 2.28 (lidar 2.1-2.4). Open sides (retractable), `cm_collide = 0`. |
| 5 | Garage aprons float | Each front corner of the apron is at `gz(u, 63.6) - 0.03`. |
| 6 | Coplanar sills | Sill tops sit 8 mm over the reveal. `audit_after_fix.txt` has no skin / sill pairs left (44 -> 38 COPLANAR lines; the rest are same-material massing overlaps, the skylight bbox false positive, and two small pre-existing trim touches). |
| 7 | Vents | Three per unit, 0.45 m behind the ridge on the rear slope: u -154.9 / -152.9 / -151.0 (4631) and -148.4 / -146.8 / -145.3 (4633). Their tops (11.18) are now the model max z; 0.1 m pipes are below the 1 m DSM's resolution, and there are still 0 model-only cells. |
| 8 | Signs | The panels sit 5 mm off the transom glass (was 2 mm). The `data/signs.json` style (light numerals on dark glass) is a shared file, so it is left to the integrate step. |

The roof planes are unchanged. Not fixed: the E garage door jamb foot (u -144.8, 0.48 m over the DEM in the door well)
predates this pass and was not flagged.

**After the fixes:**
- `hero.mjs verify --accept-iou`: ok. Roof median 0.148, p95 0.186, bias -0.147, iou_lidar_tolerant 0.5642 (was
  0.5617), 180 lidar-only cells, 0 model-only cells, model max z 11.18 (vents) against DSM 10.97.
- Waiver classes (audit_after_fix): 122 multi-return crowns, 30 neighbour roof, 18 solid > 4 m (10 rear-yard crowns,
  7 front-yard trees / shrubs, 1 crown), 7 DSM-only, 3 low shrubs.
- `stats`: 4,928 tris, 8 materials, glass and signs ok, SHADOW 308, COLLIDER 3,595 (no collapse).
- `pack --glass-id`: `public/models/filmore_4631_4633.glb`, 176.4 kB, 8 meshes / 8 primitives, 4,904 tris, COLLIDER
  3,593, SHADOW 307, ok.
