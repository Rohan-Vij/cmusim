# Alumni Hall (University of Pittsburgh): independent fidelity review

Reviewer pass 3, 2026-12-12. I did not build this model. I reviewed it and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. This is the Pitt building at 4227 Fifth Ave
(the former Masonic Temple, `cmu:false`), not the CMU hero `alumni_hall`.

Scripts in `renders/review/` (adapted from the PAA review):
- `audit.py`: object audit (bounds in grid G, bottom vs DEM), massing closure, buried-glass check, coplanar scan,
  lidar-only classification (`lidar_only.json`) and collider top-surface walk profiles. Output in `audit.txt`.
- `walk2.py`: door-approach profiles with rays cast from below the portal heads, plus horizontal knee/chest rays
  against the collider sources to find what blocks the walk. Output in `walk2.txt`.
- `multi.py`: WORKBENCH renders with backface culling on, as in the runtime. Shadows are off because Workbench stencil
  shadows streak across the open detail meshes (the streaks in `renders/facades/` come from that, not the geometry).

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `pitt_alumni_hall`). I re-ran
`hero.mjs verify` with the waiver reason under Lidar metrics, so `hero/verify.json` now carries it (`ok: true`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+43.5°): u runs along
Fifth Ave toward Tennyson Ave, v runs across the block toward the rear lot. Base lines: SW u −502.25, NE u −441.85,
SE v 518.85, NW v 554.85. The model is `PITT_ALUMNI_HALL` in `blender/pitt_alumni_hall.blend`: 29 mesh objects,
48,124 tris, 8 materials, 1 sign.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run. Both match the facade pass.
- `audit.py` / `walk2.py` (above). Massing: 20 volumes, 0 non-manifold edges, all positive volume. Buried glass: none.
- Raw lidar (`src/_pts.npy`) through `src/grid.py` at the Lytton landing (u −513..−501.5, v 521–535, p50).
- WORKBENCH renders in `renders/review/`: `top`; 8 obliques `obl000`–`obl315` (90 m out, 85 m up, named by the world
  heading the camera looks toward); eye level `fifth_far`, `fifth`, `door`, `stair`, `order`, `corner_s`, `corner_e`,
  `lytton`, `lytton_door`, `lytton_n`, `gable`, `tennyson`, `tennyson_door`, `rear`, `rear_dock`.
- Google Maps, Dec 2026, viewed only (nothing saved or traced):
  - Street View Oct 2024 on Fifth Ave at the stair foot, heading 316 (whole SE front, stair, lantern stands).
  - Street View Sep 2022 on Lytton Ave, heading 46 (SW base, door, rosettes, stair under construction fencing).
  - Street View Sep 2022 on Tennyson Ave near Fifth, heading 226 (NE base, door, stair, lamp posts, planter rail).
  - Street View Nov 2020 in the rear lot at about G (−463.9, 568.3), heading 136 (annex, dock, doors, stair, ramp).
  - Google 3D oblique from over Fifth Ave, heading 316, tilt 55 (roof, vents, copper boxes, rear annex).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median residual 0.150 m (on the 0.15 target), p95 0.41 m, bias −0.13 (1 m max-DSM on a 21.5° slope, NOTES), 0 model-only cells, model max 52.05 vs DSM 51.92. The largest residuals (0.4–0.86 m) are the ridge vents and the edge of `M_RoofBox_W`, all small items. Tolerant IoU 0.8832 misses the gate, but no lidar-only cell is building fabric (see Lidar metrics). |
| Massing | 5 | Matches Google 3D: the temple block with a red tile gable along Fifth, pediments at both ends with corner and apex acroteria, the copper NE ventilator and two copper rear-slope boxes, the white ridge vents, and the low three-part rear annex with dark flat roofs. |
| Fifth Ave (SE) face | 5 | Matches Street View Oct 2024: 12 Ionic pilasters, 9 windowed bays with the two end bays blind, a pedestal window under each tall window, the frieze rosette panels, the dentil/modillion cornice, the base cornice, the centre portal on its cornice with consoles, the tall bronze tripod lantern stands on the cheek blocks (`fifth`, `door`), and the centre rails. |
| Lytton (SW) face | 4 | Matches Street View Sep 2022: 5 base windows, the door, 1 window toward Fifth, and 6 rosettes with none over the door. 8 pilasters with 5 windowed bays in the order and the pediment with its medallion. What costs a point: the cheek walls are 0.3 m over the landing where the lidar has 0.55–0.6, and the two lamp standards at the stair foot are missing (defect 5). |
| Tennyson (NE) face | 3 | The elevation matches Street View (door in the 2nd bay from Fifth, 1 window and rosette toward Fifth). The approach does not: the landing and treads sit under the terrain (defect 1), the real stair is about 7 m wide with two flights down to the sidewalk, and its globe lamp posts are modelled as wall lanterns (defect 4). |
| Rear (NW) | 3 | The annex volumes, the central wood double door with transom, the two white doors with transoms, the three windows over them and the flood lights match Street View Nov 2020. The dock layout does not: the real stair is in front of the SW white door, not centred on the wood door, and there is a ramp along the wall at the NE end (defect 2). The annex brick is tan here and pale grey-cream in Street View (defect 3). |
| Roofs | 4 | Ridge roll, crown lips, tile ribs, raking cornices set 1.5 m forward of the tympana, medallions, louvred ventilator. The rib/slope coplanar hits (20, both `MAT_RoofTileRed`) cannot flicker visibly because both sides have the same material. Nothing missing that Google 3D shows at this scale. |
| Ground contact | 4 | Every skin is buried 0.97–2.5 m; no glass is below grade; the Fifth upper flight sits 0.17 m over the terrace walk; the Lytton stair foot is 0.07 m over the DEM; the dock sits on the lot. The Tennyson landing and treads are up to 0.17 m under the DEM (defect 1). Along Tennyson and the NE half of Fifth the DEM (9.2–9.7) is above `PLINTH` 9.15, so the plinth is hidden; the raised planting strip makes that plausible. |
| Entrances & street | 3 | **Fifth:** `walk2` climbs 4 risers of 0.169 from the terrace (8.87) to 9.55 and stops at the inner glazed door at v 520.4; the centre rails are `cm_collide 0`, so nothing blocks the walk. The upper flight lines up with the landscape walk `alumni_hall_walk` (u −474.6..−469.4, to v 518.7). **Lytton:** 10 risers of 0.19 from 7.96 to the 9.67 landing, and the door stops the walk at u −502.0. **Tennyson:** walkable only because the terrain is above the treads (defect 1). **Rear:** 8 risers of 0.187 from 8.48 to the 10.10 dock, door stop at v 559.8; layout wrong (defect 2), and the dock-edge railings do not collide (defect 6). |
| Model quality (web) | 5 | 48,124 / 60k tris; 8 materials (at the limit), glass naming ok (`MAT_Glass`, double-sided; the rest culled); SHADOW 268 / 3,000; COLLIDER 15,316 / 16,000 (little headroom, see defect 7). The massing is closed, all three detail collections are `cm_collide 0`, and `SIGN_1` carries `4227\nFIFTH AVE` as a 12-tri panel. The coplanar pairs are hidden faces only: trim tops under the cornice soffit at 40.6, glass/sash/reveal bottoms at the 11.1 sills, and skin tops under the base cornice at 20.6. |

## Lidar metrics

`hero.mjs verify pitt_alumni_hall --accept-iou "..."`, re-run 2026-12-12. Numbers unchanged from the facade pass.

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.150 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.408 m | ≤ 1.0 ✔ |
| iou_lidar (raw) | 0.8109 | |
| iou_lidar_tolerant | **0.8832** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.8917 | |
| cells lidar-only > 1 m | 367 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 52.05 / 51.92 | |

My classification of the 367 lidar-only cells (`audit.py`). All are in the 6 m ring; none is inside OSM, and none is
inside a neighbour's outline.

| class | cells | what it is |
|---|---|---|
| multi-return | 207 | tree and shrub crowns: 152 on the Fifth Ave terrace, 48 on the Tennyson strip, 7 on Lytton |
| solid > 4 m | 108 | 68 Fifth Ave street-tree crowns 4–11.7 m over the terrace (v 512.5–516.5, the row of crowns in Street View); 29 Tennyson planting-strip shrubs/trees 4–6.8 m at u −439..−435; 11 the small tree at the Lytton rear corner (u −508..−506, v 548–554) |
| low (< 4 m) | 38 | the same Tennyson and Lytton-corner planting; 2 cells at the Lytton stair foot (u −507.5, v 524.3 / 531.4) next to the lamp standards (raw points 11.7–11.9) |
| DSM only | 14 | interpolation |

**The waiver is fair.** The reason now stored in `verify.json` for the export lane:
"367 lidar-only cells, none Alumni Hall structure (renders/review/audit.py): 207 multi-return street-tree and shrub
crowns (152 Fifth Ave terrace, 48 Tennyson strip, 7 Lytton); 108 solid 4-12 m tree crowns (68 Fifth Ave street trees
4-11.7 m over the terrace at v 512.5-516.5, 29 Tennyson planting-strip shrubs 4-6.8 m at u -439..-435, 11 Lytton
rear-corner tree at u -508..-506 v 548-554); 38 low (<4 m) shrubs, lamp posts at the Lytton stair foot and the same
planting; 14 DSM-only; 0 model-only cells".

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled or floating, the massing and roof match lidar and Google 3D, the
three street elevations match Street View bay for bay, and every budget passes `hero.mjs stats`.

### MEDIUM

**1. The Tennyson landing and stair are buried under the terrain, and the stair is too small.**
- **Where:** `PITT_ALUMNI_HALL_FACADE_NE`, built by `side_landing("NE", half=2.4, depth=2.4, n_r=4, tread=0.45)` in
  `facades.py` with `SILL["NE"] = 9.60`. Door at world (−683.78, 78.66), G (−441.85, 527.74). Landing
  u −441.85..−439.45, v 525.3..530.2; treads to the foot at u ≈ −438.2.
- **Evidence:**
  - `walk2.txt` / `audit.txt` (`tennyson_door_centre`, `tennyson_landing_along`): the landing top is 9.60 and the
    DEM under it is 9.64–9.70, so the terrain covers the landing and the door threshold by up to 0.10 m.
  - The treads at 9.212 / 9.342 / 9.471 lie under DEM 9.25–9.56: up to 0.17 m under (at u −439.0: tread 9.342,
    DEM 9.509).
  - `renders/review/tennyson_door.png` and `corner_e.png`: only the sloping cheek walls and handrails show; the
    treads are hidden by the ground.
  - Street View Sep 2022 (Tennyson, heading 226): a stair about as wide as the space between the two flanking windows
    (≈ 7 m), an upper flight of about 4 risers, a short landing, and a lower flight of about 4 risers that reaches the
    sidewalk. The DEM falls from 9.70 at the wall to 8.46 at u −434.3 (the sidewalk), 1.24 m in all.
- **Fix:**
  - Set `SILL["NE"]` to the max DEM over the landing + 0.03 (≈ 9.73), for both the door and the landing top.
  - Replace the single 4-riser flight with two flights down to the sidewalk: about 9 risers of ≈ 0.14 m (e.g. 4 +
    mid-landing 1.2 m + 5), foot at u ≈ −434.5, half-width ≈ 3.4. Check every tread top is ≥ DEM + 0.02 across its
    width, and keep each riser ≤ 0.35 m in the collider.
  - Use plain boxes and keep the cheek walls; watch the collider budget (defect 7).
  - Re-run `walk2.py`: the top must be 0–0.05 m over the DEM everywhere on the approach.

**2. The rear dock stair is centred on the wood door; in Street View it is in front of the SW white door, with a ramp
at the NE end.**
- **Where:** `PITT_ALUMNI_HALL_FACADE_NW` (dock boxes and the 3.6 m stair notch at `ac`, G u −472.77, world
  (−728.26, 80.64)) and the dock rails in `_TRIM_DETAIL`, in the "rear annex" block of `facades.py`.
- **Evidence:** Street View Nov 2020 from G (−463.9, 568.3), heading 136 (facing −v, so image right = −u = SW):
  - The concrete dock face is solid and unbroken in front of the wood double door.
  - The stair (about 6–8 risers, with rails) drops straight out from the dock in front of the **SW** white door, at
    u ≈ −477.4, and runs on SW of it to about u −481.
  - At the NE end a ramp with a sloping railing runs along the wall and down toward the NE (+u).
  - The model has the stair notch at the wood door, dock flanks on both sides, and no ramp.
- **Fix:**
  - Close the notch: build one dock box over s = ac − 8.0..ac + 8.0.
  - Cut the stair at s ≈ ac − 6.4..ac − 2.8, perpendicular to the wall. Keep 8 risers to the 8.4–8.5 lot. The door
    at ac − 4.6 stays on the dock.
  - Add a ramp box along the wall from the NE end of the dock (10.1) down to the lot (≈ 8.45), at ≤ 1:12 if there is
    room, else as in Street View. Give it a sloping rail.
  - Move the railings to the dock edges that remain open.
  - Confirm left/right with a second pano before building.

### LOW

**3. The rear annex brick is tan; Street View shows pale grey-cream brick.**
- **Where:** `MAT_BuffBrick` (0.74, 0.66, 0.53) on `M_Annex_W/Mid/E`.
- **Evidence:** Street View Nov 2020 shows a light grey-cream face brick close to the limestone tone; the renders
  (`rear.png`, `obl135.png`) read clearly tan/brown.
- **Fix:** Switch the annex to the existing shared `MAT_CreamBrick`, using the colour the other heroes give it. This
  still gives 8 materials, because it replaces `MAT_BuffBrick`.

**4. The Tennyson stair has globe lamp posts, not wall lanterns.**
- **Where:** the two wall lanterns either side of the NE door in `_TRIM_DETAIL`
  (`renders/review/tennyson_door.png`).
- **Evidence:** Street View Sep 2022 shows a post with a white globe on the Fifth-side cheek next to the door, and a
  second one on the planter wall at the NW end of the stair. Neither is on the wall.
- **Fix:** When rebuilding the stair (defect 1), replace the wall lanterns with two posts of about 3 m with globes,
  in `MAT_WhiteMetal` / `MAT_DarkBronze`, on the cheek ends.

**5. The Lytton cheek walls are low, and the lamp standards at the stair foot are missing.**
- **Where:** `side_landing("SW", ..., wall_h=0.3)`, cheek walls at v ≈ 524.2 and 531.3; stair foot u ≈ −507.85.
- **Evidence:** raw lidar p50 (`grid.py 43.5 0.5 -513 -501.5 521 535 50 1`) gives cheek tops of 10.2–10.3 at
  u −505..−504, 0.55–0.6 m over the 9.67 landing, falling to 9.4–9.5 at u −507. There are two isolated returns of
  11.7–11.9 at u −508.0..−507.5, v 523.5–524.0 and 531.0–531.5, about 3.9 m over the 7.9 sidewalk: lamp standards.
- **Fix:**
  - Set `wall_h` to 0.55 for SW.
  - Add two lamp standards (post plus lantern, `cm_collide 0`) at about G (−507.8, 523.8) and (−507.8, 531.2), tops
    at ≈ 11.8.

**6. The rear dock-edge railings do not collide, so the player can walk off the 1.6 m dock edge.**
- **Where:** the dock railings and the centre stair rail at `fan` w = 6.1 in `_TRIM_DETAIL` (`cm_collide 0`).
- **Evidence:** `walk2.txt` `rear`: the chest ray hits the visual centre rail on the stair centre line (0.14–0.44 m)
  but the collider has nothing there. The player passes through the centre rail and can step off the dock edge.
- **Fix:**
  - After defect 2, drop the centre rail on the new stair.
  - Put the dock-edge top rail into `FACADE_NW` as one thin collidable box per run (a few tris each), so the edge stops
    the player.

**7. Collider headroom is small: 15,316 / 16,000.**
- **Where:** `COLLIDER_PITT_ALUMNI_HALL`. Its source is render-minus-relief, with the upper part decimated.
- **Risk:** defects 1 and 2 add stair boxes in the walk zone, which is kept at full detail.
- **Fix:** build the new treads as single boxes (12 tris each, no bevels), then re-run `hero.mjs stats`. If it goes
  over, move the base-window rosettes and the sill/head courses into `_TRIM_DETAIL`: they are relief, not walkable.

## Not defects (checked)
- Fifth Ave lantern stands: the tripod bronze stands with octagonal globes on the cheek blocks match Street View.
- Base-to-order proportions, the pedestal windows and the frieze rosette panels: Street View matches.
- The rear main-block wall is modelled in `MAT_Limestone` although Wikipedia says brick. The visible part above the
  annex reads pale in Street View and Google 3D, so I accept the facade pass's choice.
- Landscape hand-off (NOTES): the Fifth lower flight and walk belong to `cathedral_heinz.json` and line up with the
  model. The Tennyson planting strip railing and the trees in front of every face belong to the landscape lane and to
  `tree_hero_clash` at integration.

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted in `src/facades.py` and `src/massing.py` (pre-fix copies: `src/*_preexport.py.bak`). Re-run with
`blender -b blender/pitt_alumni_hall.blend --python blender/reference/pitt_alumni_hall/src/facades.py`. Walk profiles
of the new approaches: `src/fix/walk_fix.py` → `src/fix/walk_fix.txt`. Check renders (WORKBENCH, inside a render-lock
slot): `renders/export/` (`tennyson_door`, `corner_e`, `rear_dock`, `rear`, `lytton_door`).

| # | Defect | Fix |
|---|---|---|
| 1 | Tennyson landing and stair buried, too small | `SILL["NE"]` is now computed as the max DEM over the landing (±3.4 m, out to 2.5 m) + 0.03 = **9.727** (door threshold and landing). New `tennyson_stair()`: half-width 3.4, 9 risers of 0.139 in two flights (4 + a 1.2 m mid-landing + 5) to the sidewalk foot at u −434.5 (DEM 8.47). Each tread edge is pushed out until the max DEM across the stair width + 0.02 is under the next tread. Every tread top is 0.016–0.19 m over the highest DEM under it. Plain boxes; cheek walls follow the landing, the two flights and the mid-landing. `walk_fix.txt`: the landing is 0.03–0.10 over the DEM (0.03 at the wall), the walk climbs every riser and stops at the door at u −441.85. |
| 2 | Rear dock stair misplaced, no ramp | Re-checked on the Nov 2020 pano (headings 105, 136, 175; Chrome inside a render-lock slot). The stair sits **between** the SW white door and the wood door, not centred on the white door as the review read it. The dock face is solid in front of the wood door. The dock ends about 1.4 m NE of the NE white door, and a narrow ramp with an iron rail runs down along the wall to the NE. Built: dock s = ac−10..ac+6 (u −482.77..−466.77), 6.2 m deep, top 10.10. Stair notch s = ac−4.0..ac−1.2 (u −476.77..−473.97) from w 3.8, 9 risers of 0.179 to the lot (8.49). Side and centre rails are visual. A 1.3 m ramp along the wall from the dock's NE end runs 8 m down to the lot at 9.03 (about 1:7.5), with a curb and a collidable sloping rail. The doors keep at least 3.8 m of dock in front of them. |
| 3 | Annex brick tan | `M_Annex_W/Mid/E` now use the shared `MAT_CreamBrick` (0.80, 0.76, 0.66), the Hamerschlag/Porter values. `MAT_BuffBrick` is gone, so there are still 8 materials. |
| 4 | Tennyson wall lanterns | Removed on the NE door only (Lytton keeps its own). Two 3 m globe posts (`MAT_DarkBronze` / `MAT_WhiteMetal`, TRIM_DETAIL, cm_collide 0): one on the Fifth-side cheek by the door, one on the NW cheek at the head of the stair. |
| 5 | Lytton cheeks low, lamp standards missing | `wall_h` 0.55 for SW. Two globe lamp standards (cm_collide 0) at G (−507.8, 523.8) / (−507.8, 531.2), tops 11.8. They cover 2 lidar-only cells (367 → 365). |
| 6 | Dock-edge rails don't collide | The pano shows the dock front open, with no rail along it (a loading dock), so the long dock-edge railings are gone. The rails that remain on the dock beside the stair head and the ramp rail have collidable top rails in FACADE_NW. The stair's centre rail is kept but stays visual, since the pano shows one. |
| 7 | Collider headroom | New treads and dock parts are single boxes. COLLIDER 15,346 / 16,000 (was 15,316). `"collapsed"` is not set (mode "upper decimated", as before). |

Numbers after the fixes:
- `hero.mjs verify` (with `--accept-iou`): tolerant IoU 0.8838 (waived; reason updated to 365 cells), roof median
  0.150, p95 0.408, model-only 0. `ok: true`.
- `hero.mjs stats`: 49,196 tris, 8 materials, glass naming ok, SHADOW 268, COLLIDER 15,346. `ok: true`.
- `hero.mjs pack --glass-id`: 1,246.1 kB, 8 meshes / 8 primitives, 49,184 tris, `ok: true`.
