# 5222-5224 Forbes Avenue: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model, and I changed nothing in it. The .blend was never saved: every
probe and render ran from scripts in Blender `-b` with no `save_mainfile`.

A first review run was cut off at 04:30 when Windows Update restarted the PC for the 2026-12 security update
(KB5143579). The System log shows a planned restart by `MoUsoCoreWorker.exe`, Kernel-Power 109 "Power Action Reboot",
and "last shutdown's success status was true": the PC did not crash. That run had already written `audit.py`,
`audit.txt`, `lidar_only.json`, `multi.py` and every render in `renders/review/`, all from the current .blend (saved
04:25, unchanged since). I reused them, re-ran `renders/review/probe.py` (its output was lost in the restart), and did
the Street View check again.

Scripts (all in `renders/review/`):
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification. Output in
  `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders. REF is hidden except the terrain.
- `probe.py`: DEM profiles along the walls and stairs, rear stoops, downspouts, the sign, and the stair tread tops.

The renders and the Chrome session each held a `render-lock.mjs` slot (owner `forbes_5222_5224`), and the slot was
released afterwards.

Frame: grid G from NOTES.md, with origin (684.232, -334.442) and rotation +28.95°. +u = ENE toward Forbes Ave, +v = NW,
and `h = Z - 20.61`. World `x = 684.232 + 0.8750 u - 0.4840 v`, `y = -334.442 + 0.4840 u + 0.8750 v`. The model is
`FORBES_5222_5224` in `blender/forbes_5222_5224.blend`: 34 mesh objects, 3,932 tris, 8 materials and `SIGN_1`, built
by `src/massing.py` and `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats` from 08:11-08:12 today, on the same .blend. Both match the facade pass.
- Raw lidar (`src/_pts.npy`, 31,112 returns) in grid G: low returns in 0.5 m bands in front of the porch.
- Renders in `renders/review/`:
  - `top`;
  - 8 obliques, `obl000` to `obl315`;
  - eye level: `front` (the facade pass's head-on pano spot), `front_se`, `front_nw`, `porch`, `rear` and `rear_se`.
  - `porch_close`, `door5224`, `se_side` and `nw_side` are badly framed (the camera sits against a wall or the landing
    block). I did not use them.
- Google Street View, Nov 2024. I only viewed it: nothing was saved or traced.
  - Pano `QoQoPqR4WdwwGQJJHDn2sA`, across Forbes, headings 240-243, wide and 35° FOV: the front, the porch, the
    stairs, the lawn bank and the "5224" plaque.
  - Pano `dQ2kcGL1LMLBBEkcj2fh7w` (5231 Forbes), heading 290: the SE gable, the enclosure's SE window and the stairs
    from the SE.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Walls:** the gable walls come from 123 and 164 wall returns (v -0.03 / 9.99, mad 0.06 m), and the rear wall from 16 returns at u 1.25. **Roof:** two plane fits with median residuals of 0.02-0.03 m. **Verify:** roof median 0.084 m, p95 0.386 m, 0 model-only cells. **Footprint:** the model follows the lidar, which is 1.85° off the OSM outline. This is correct. |
| Massing | 5 | Every element sits on its own lidar fit: the side gable (ridge h 9.96, ~24°), the 0.75 / 0.90 m eaves, the 0.42-0.46 m rakes, the rear shed dormer (v 2.45-7.15, plane fit 0.025 m), both chimneys and the low porch shed roof. Street View agrees: a low side gable, no front dormer, a full-width porch roof, and a stub chimney at the NW end. All 10 massing volumes are closed, with positive volume and 0 non-manifold edges. |
| Front (+u) elevation | 4 | It matches Street View bay for bay. **Upper floor:** 4 single windows, paired at the party wall. **5224 (SE):** the brick enclosure, with a narrow / picture / narrow triple window, a white door in a limestone-quoined surround, the "5224" plaque below the window and a white basement door left of stair A. **Centre:** the CMU block under the door landing, with an iron guard on the landing. **5222 (NW):** the open porch with tan columns, an iron rail and two windows. Only the stairs are wrong (defect 1). |
| SE / NW gables | 3 | The SE gable is partly seen from 5231 Forbes: the enclosure's SE window, a second-floor window near the front and the attic window under the peak, all modelled. The other gable openings are assumed: two a floor at u 3.30 / 9.20, and the NW gable mirrors the SE. Nothing contradicts them (defect 4). |
| Rear (-u) elevation | 3 | Hidden by trees in every image. The shed dormer is lidar-exact. Its 4 windows, and the rear doors, stoops and windows, are typical for the type (defect 4). The stoops are grounded: pad tops at h 1.18 / 1.13 on DEM 1.15 / 1.09, and the bottoms are buried. |
| Roofs | 5 | Dark shingle side gable with white fascias, rake boards and K-gutters. The dormer has a light face. The chimneys have corbelled tops, limestone caps and clay flues. The porch roof follows its measured break (5.20 → 4.80 → 4.08). Each unit has a plumbing vent. |
| Ground contact / site | 3 | Nothing is buried or floating (the audit's BURIED list is empty). The skins are buried 0.4-2.8 m. The NW porch downspout reaches the DEM (h -2.12 on -2.16). But the two front flights run 15 and 18 risers out to u 21 to follow the 1 m DEM, while Street View shows ~5-6 risers landing on a level walk (defect 1). |
| Model quality (web) | 4 | 3,932 / 60k tris and 8 / 8 materials, so 8 packed meshes. `MAT_GlassDark` is double-sided, and every opaque material is back-face culled. SHADOW is 148 / 3,000 tris and COLLIDER 2,610 / 16,000. Every detail object has `cm_collide = 0`. One visible coplanar pair (defect 2). The other COPLANAR lines are bounding-box artifacts (the boxes do not overlap: the deck stops at u 16.00 and v -0.03, the skins start at 16.01 and -0.09) or same-material touches. |
| Signs | 4 | `SIGN_1` has `text` "5224". It is a 0.44 × 0.18 m box (12 tris, `cm_collide = 0`) on the enclosure front under the window's NW end, h 1.58-1.76, where Street View shows the plaque. `text.ts` picks the face pointing away from the building, so the back face at u 16.04, flush with the skin, is not used. There is no `data/signs.json` style yet (defect 3). |

## Lidar metrics

`hero/verify.json` (08:12, current .blend):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.084 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.386 m | ≤ 1.0 ✔ |
| roof_bias_median | -0.077 m | (max-of-cell DSM over a 24° slope) |
| iou_lidar_tolerant | **0.4937** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.8207 | |
| cells lidar-only > 1 m | 241 | see below |
| cells model-only > 1 m | 0 | 0 ✔ |
| model_max_z / dsm_max | 30.73 / 32.93 | the DSM max is tree crown |

**The IoU waiver is fair.** All 241 lidar-only cells are in the 6 m ring, and none is inside the house (`audit.txt`,
`lidar_only.json`):

| Class | Cells | What it is |
|---|---|---|
| multi-return tree crowns | 127 | the street trees and the rear canopy |
| solid > 4 m | 40 | the walls / roof edges of 5216 (v 10.4-15.4) and 5228 (v -3..-5.5), plus crown tops in front (u 15-21) |
| inside neighbour outlines | 50 | 25 in way/544173747 (5216) and 25 in way/544174014 (5228) |
| no points (DSM only) | 13 | interpolation |
| low < 4 m | 8 | the rear fence, shrubs and street-tree edges |
| crown tops > 14 m | 3 | crown tops |

The recorded reason ("241 cells outside the house... tolerant IoU 0.966 with neighbour and tree cells removed...
model-only cells 0") stands.

## Prioritized defects

No HIGH defects. The massing is lidar-exact, every budget passes, nothing is buried or floating, and the street front
matches Street View element for element.

### MEDIUM

**1. The front stairs are about 2.5× too long, and the porch base looks about 1 m too tall.**
- **Where:** `F_Porch` (`FORBES_5222_5224_PORCH`) and their rails in `F_Porch_detail`.
  - **Stair A (5224):** v 1.00-2.60. Landing at h 0.35 (u 16.04-17.10), then **15 risers** of 0.18 m down to h -2.17 at
    u 21.02.
  - **Stair B (5222):** v 5.25-6.35. **18 risers** from u 16.04 down to h -2.36 at u 20.80.
  - In world terms they run from about (698.6, -326.2) out to (702.6, -322.9 … -320.9).
- **Evidence:**
  - Street View head-on (pano `QoQo…`, heading 243) and from 5231 Forbes.
  - Stair A has about 5 risers from a level concrete walk up to its landing. Stair B has about 6 risers from the walk
    up to the porch floor.
  - The walk runs along the foot of both stairs and on SE past the basement door. The CMU block under the door landing
    is ~1.2-1.3 m tall above it. In front of the walk, a steep lawn bank falls to the sidewalk.
  - This puts the walk at about **h -0.45 ± 0.2**.
  - The lidar has returns at h -0.23 to -0.35 across v -1..7 at u 16.5-17.5. That is a level surface, consistent with
    the walk and the bottom treads. The 1 m DEM (-1.6 to -2.0 at u 16-17) smooths the terrace and the bank into one
    steady slope.
  - The facade pass ran the flights out to the DEM to keep them grounded (NOTES.md). That trade-off now makes the most
    visible street-facing feature wrong: two 5 m concrete flights and a ~2.4 m exposed porch base, where the real ones
    are ~1.5 m flights and a ~1.2 m base.
- **Fix** (in `facades.py`; massing untouched, so the shadow proxy is unchanged):
  1. **Stair A:** keep the h 0.35 landing. Go down **4 risers** (0.19 m) from u 17.10 to the walk, with the foot at
     about u 17.95.
  2. **Stair B:** **6 risers** (0.183 m) from the porch floor 0.70, with the foot at about u 17.45.
  3. **Walk:** add a `MAT_Concrete` slab, top **h -0.40**, at u 16.04-19.0 and v -0.60..6.60. It runs under both stair
     feet and in front of the basement door (v 0.20-0.82). Its front and side faces go down to 0.1 m below the DEM.
     The rails end at the new stair feet.
  4. **Collider:** the slab must stay in it (collide on), so players can walk off the stairs.
  5. **The bank in front of the walk is a landscape job:** a lawn bank from h -0.45 at u 19 down to the sidewalk at
     u ~22. Put it in the manifest note, or in the area's landscape spec when it is next landscaped, so the slab's
     ~1.5 m front face is covered by graded lawn.
  6. **If landscaping is not available before integration,** keep the current DEM-following flights. That is
     acceptable: they are grounded and playable. Record "front stairs lengthened to meet the 1 m DEM (real: ~5-6
     risers to a terrace walk at h ≈ -0.45)" in the manifest note.

### LOW

**2. The 5224 door-head soffit is coplanar in two materials.**
- **Where:** `F_Encl_Front_skin` (`FORBES_5222_5224_FACADE_E`) has a downward (-Z) face at Z 23.71 (h 3.10), about
  u 16.04-16.09, v 3.5-4.4, world about (696.38, -323.23, 23.71). There, the limestone head (`MAT_CastStone`) and the
  brick opening top (`MAT_BrickRed`) overlap (audit: 0.86 × 0.5 m bbox).
- **Effect:** stone/brick flicker in the door head. You see it from the door landing (h 0.86) looking up into the
  doorway.
- **Fix:** drop the brick reveal's top face in the door hole, the same way the bottom reveal was dropped for
  `stepped` holes. Or start the stone head's soffit 5 mm lower (h 3.095).

**3. `SIGN_1` "5224" has no style entry.**
- **Where:** `SIGN_1` (`FORBES_5222_5224_SIGN_DETAIL`), u 16.04-16.06, v 2.28-2.72, h 1.58-1.76.
- **Effect:** it uses the default light text. Street View shows a small plaque with dark numerals.
- **Fix:** `data/signs.json` is a shared file, so this belongs to the integrate step, not this lane. Add `"SIGN_1":
  { "style": { "font": "sans", "colour": "#2a2a2a", "align": "center" }, "source": "Street View Nov 2024, plaque left
  of the 5224 door" }`. Check the colours once more against the pano when you do.

**4. The gable and rear openings are mostly assumed.**
- **Where:** `F_SE_skin` / `F_SE_detail`, `F_NW_skin` / `F_NW_detail`, `F_Rear_skin` / `F_Rear_detail` and
  `F_Dormer_skin` / `F_Dormer_detail`.
- **Evidence:**
  - Seen from 5231 Forbes: the SE gable's front second-floor window, its attic window and the enclosure SE window.
  - Hidden: the NW gable (2.5 m from 5216) and the whole rear (trees).
  - Nothing contradicts the model.
  - The rear door sills (h 1.28-1.33) sit ~0.3 m above the first floor (FL1 1.01), because the rear yard is higher.
    That is plausible for a hillside twin.
- **Fix:** none. State it in the manifest `note`: "gable, rear and dormer openings typical for the type; rear hidden
  by trees".

**5. Hidden massing piers (nit).**
- **Where:** `M_PorchPier_SE` and `M_PorchPier_Mid` (`MAT_BrickRed`, u 15.55-16.00) sit inside the brick enclosure
  solid, and `M_PorchPier_SE`'s front face is coplanar with the `F_Porch` brick at u 16.00.
- **Effect:** same material, so nothing is visible. They only add 24 tris to the shadow / collider.
- **Fix:** optional. Leave them as they are, since the shadow proxy comes from the massing.

**6. Site items (integration and landscape, not this hero):**
- the terrace walk and lawn bank in front (defect 1);
- the street trees t4428 / t4421 on the Forbes verge;
- the tall rear-yard canopy over the rear eave;
- the rear fence line at h ~3 along the SE lot line.

Run `uv run python tree_hero_clash.py --hero forbes_5222_5224` at integration. The street trees are real, so shrink
`r` rather than removing them if a crown runs into the porch roof.

## Notes for the export lane

- **Verify:** the IoU waiver is recorded in `hero/verify.json` and is fair. Re-run
  `hero.mjs verify forbes_5222_5224 --accept-iou "<same reason>"` after the fixes. Only the IoU target is missed, and
  it is explained above.
- **Fix order:**
  1. Defect 1 (stairs + walk slab), or its fallback note.
  2. Defect 2.
  3. Then re-run `facades.py` (it re-execs the massing), `verify --accept-iou …`, `stats`, `export` and `pack`.
  4. Then re-run `renders/review/audit.py`. BURIED must stay empty, and the Z 23.71 door-head line must be gone from
     COPLANAR.
- **Re-render** `front` and `front_se` with `renders/review/multi.py` (under the lock). The stairs should end on the
  walk around u 18, with the CMU base ~1.2 m above it.
- **Budgets** have plenty of room: 3.9k / 60k tris, 8 / 8 meshes (do not add a 9th material: the walk is
  `MAT_Concrete`), and the collider is 2.6k / 16k.
- **Manifest:** name "5222-5224 Forbes Avenue", CMU-owned. `sources`: USGS 3DEP lidar. Google imagery is reference
  only and is not listed. The note covers defects 1 (if you use the fallback) and 4. 5216 and 5228 Forbes are
  private: name no owners or residents.

## Fixes after review (export lane, 2026-12-11)

All changes are in `src/facades.py` and stay re-runnable (the pre-fix script is `src/facades_prefix.py.bak` and the
pre-fix .blend is `src/_pre_fix.blend.bak`).

1. **Front stairs and walk (defect 1, medium): fixed.**
   - `stair_run` now takes a riser count and lands on a level walk at `WALK = -0.40`.
     Stair A has 4 risers of 0.188 from the 0.35 landing, foot at u 17.94.
     Stair B has 6 risers of 0.183 from the porch floor 0.70, foot at u 17.44.
     The handrails end at the new feet.
   - New `MAT_Concrete` walk slab: u 16.06-19.00, v -0.60..6.60, top h -0.40. Its E, SE and NW faces run down to 0.1 m
     under the lowest DEM in the area, so they stand as a CMU retaining edge. The lawn bank down to the sidewalk is left
     to the landscape spec. This is written in the manifest note.
   - The stair cheeks, landings and tread blocks now stop at the walk instead of following the DEM.
   - The basement door sits in an areaway notch in the walk: u 16.06-17.58, v 0.10-0.85, floor h -1.35, five 0.19
     risers back up to the walk (ASSUMED). The door is h -1.35..0.48, under the 0.50 band. The old DEM-following
     areaway pad was removed. The concrete base skin now runs down to 0.1 m under the lowest DEM along the porch front.
   - Re-rendered under the lock (`renders/review/after_fix/front|front_se|porch|door5224.png`). Both flights are short
     and end on the walk at about u 18. The CMU/brick base reads about 1.1 m above the walk.
2. **Door-head z-fight (defect 2, low): fixed.** The stone head soffit is now 10 mm under the brick opening top
   (h 3.09). In `renders/review/audit_after_fix.txt` the Z 23.71 COPLANAR line is gone, and there are no BURIED lines.
   The remaining COPLANAR lines are the pre-existing porch-floor / band tops (same plane, hidden or same-coloured).
3. **Sign style (defect 3):** left for the integrate step, because `data/signs.json` is shared.
4. **Assumed openings (defect 4):** in the manifest note.
5. **Hidden piers (defect 5):** left as they are.
6. **Site items (defect 6):** for integration (`tree_hero_clash.py --hero forbes_5222_5224`) and the landscape spec.

Re-verify (`hero.mjs verify --accept-iou <same reason>`): roof median 0.084 m, p95 0.386 m, tolerant IoU 0.4937
(waived, unchanged), 0 model-only cells, gate ok.
Stats: 3,740 tris, 8 materials, shadow 148, collider 2,404 (not collapsed).
Pack: 129.5 kB, 8 meshes / 8 primitives, 3,728 tris, glass-id 64 punched, ok.
