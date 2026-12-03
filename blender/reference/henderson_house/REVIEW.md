# Henderson House: independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; the massing and facade passes were done, no review existed). I reviewed the
model only and changed nothing in it. The .blend was never saved: every probe and render ran from scratch scripts in
Blender `-b` with no `save_mainfile`. The scripts are `renders/review/audit.py` (object audit, buried-glass check,
coplanar scan, lidar-only classification, adapted from the Stever House review) and `renders/review/multi.py`
(renders). The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `henderson_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+29.2°):
`u = x cos + y sin` (along the bar, ENE), `v = −x sin + y cos` (larger v = NNW, the Welch side). Model:
`HENDERSON_HOUSE` in `blender/henderson_house.blend` (40 mesh objects, 5,406 tris, 9 materials, 0 signs), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify henderson_house` and `hero.mjs stats henderson_house` (re-run; identical to the facade pass).
- `renders/review/audit.py`: bounds of all 40 objects in grid G with their bottom against the DEM; massing closure
  (10 volumes, 0 non-manifold edges, all positive volume); every vertical `*Glass*` face whose bottom is > 0.15 m below
  the DEM 0.6 m outside it (none); a cross-object coplanar scan; a re-run of verify's masks that sorts each lidar-only
  cell (`renders/review/lidar_only.json`).
- Raw lidar (`src/_pts.npy`) against the model roof planes, and 1 m max / min / count grids at the NE canopy
  (`src/zgrid.py 254 268 -644 -626 1 29.2 max|min|n`).
- WORKBENCH renders in `renders/review/` (REF hidden except terrain): `top` (image up = south), 8 obliques
  `obl000`…`obl315` (70 m out, 70 m up; the number is the world heading the camera looks toward), and eye-level
  `n_walk`, `n_close`, `ne_canopy`, `canopy_close`, `nw_entry`, `w_end`, `sw`, `s_walk`, `se`.
- Google Maps 3D, Dec 2026, viewed only, nothing saved or traced:
  - top-down at heading 29 (bar vertical);
  - camera ~60 m NNW at heading 151, 62° tilt: the whole N face, the clearest view;
  - camera N of the E end at heading 200 and 155 (NE dormer, eave notch, the NE entrance area);
  - heading 64 from the NW (N face in raking view);
  - heading 331 from the S (S face: trees only, as the facade pass found).
- Street View: none (no coverage between Welch, Henderson and Hamerschlag House, as the facade pass found).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Raw points sit +0.03 m (median, p5–p95 −0.01…+0.08) over the model's roof planes on both long slopes (1,087 N / 885 S points). Ridge 42.18 vs DSM max 42.2. Wall lines come from wall-face points. Tolerant IoU 0.728 misses the gate, but all 230 lidar-only cells are other structures or trees (see Lidar metrics). |
| Massing | 4 | Hipped bar, stone base with the 0.45 m brick set-back, two wall dormers with notched eave, SE box, two stacks, W annex all match the lidar and Google 3D. The NE "canopy" slab is well supported by lidar but its reading as an overhead canopy over an at-grade door is doubtful (defect 1). |
| N elevation | 5 | Google 3D (heading 151): 2 rows in rubble fieldstone, 2 in brick, the upper one tight under the soffit; the column module end-single / dormer / single / 3 pairs / single / dormer / end-single matches the model to within a window width at every column; downspouts split the face in three; the dormers rise off the wall through the eave. |
| S elevation | 3 | Hidden by trees in every Google view and no Street View. The model mirrors the N columns and omits the ground row; reasonable, but unconfirmed. |
| E / W ends | 3 | W end: brick over stone and the dark mechanical annex with two white fans (Google top-down) are right; the column counts are unconfirmed. E end is hidden by Hamerschlag House (0.9 m gap at the eaves) and a tree; not checkable. |
| Entrances | 3 | NW door with hood and steps is plausible (lidar 30.6–30.8 returns). The NE entrance is uncertain (defect 1) and its transom is cut by the slab (defect 3). |
| Roofs | 5 | Grey hipped roof on the points, 2 white stacks on the S slope at the Google 3D positions, white hatch on the W hip, white-capped SE box above the hip, eave notches at both dormers and the SE box, gutters and ridge cap. |
| Ground contact | 5 | BURIED list empty. NW door glass bottom 28.46 over DEM 28.23, NE door 28.64 over 28.36, both on cast-stone steps buried 0.1–0.6 m. Every skin buried 0.3–2.2 m. Door frames rest on the thresholds (0.09–0.22 over the DEM, on the steps). |
| Model quality (web) | 4 | 5,406 / 60k tris; 9 materials; glass naming ok (`MAT_GlassDark`, double-sided); opaque materials back-face culled; SHADOW 174 / 3,000, COLLIDER 3,420 / 16,000; massing closed; every detail object `cm_collide = 0`. Coplanar lintel/head faces on 43 windows (defect 4). No `SIGN_` (defect 6). |

## Lidar metrics

`hero.mjs verify henderson_house` (re-run 2026-12-02, unchanged from the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.195 m | ≤ 0.15 ✘ (explained below) |
| roof_residual_p95_abs | 0.324 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.194 m | |
| iou_lidar (raw) | 0.5979 | |
| iou_lidar_tolerant | **0.728** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.7645 | |
| cells lidar-only > 1 m | 230 | see below |
| cells model-only > 1 m | 2 | target 0 ✘ (annex, mask artefact) |
| model_max_z / dsm_max | 42.21 / 42.2 | |

**Roof median 0.195 is the DSM's max-of-cell bias.** My own check of raw points against the model planes
(z = 42.18 ∓ 0.417·(v + 647), u 236–255, stacks excluded) gives median +0.034 (N) / +0.031 (S), p95 +0.08. The roof
is on the points; do not lift it.

My classification of the 230 lidar-only cells (all in the 6 m ring, none inside OSM; `renders/review/lidar_only.json`):

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 120 | tree crowns: N side, the big SE crown, W end |
| neighbour (Hamerschlag House outline) | 63 | its flat 38.6–38.8 roof starting 0.9 m E of the E eave |
| solid > 4 m | 25 | 15 crown cells (u 223–237 and 250–256 on the N side, 1 at the SE crown); 6 Hamerschlag roof-edge cells outside its OSM outline (u 266.9–270.9, 36.6–39.4); **3 the timber gazebo / pergola between Henderson and Welch** (u 240.6–241.6, v −635.6…−637.4, flat 32.84–32.90, 4.7 m over grade, spread ≤ 0.4; the round brown structure in Google top-down) |
| low (< 4 m) | 10 | shrubs north of the canopy (u 256–262, v −634…−637) and a level 32.2–32.55 line at u 252–256, v −637…−639.4 (hedge, or a railing; see defect 1) |
| DSM only | 10 | interpolation under crowns |
| solid > 14 m | 2 | crown tops |

None is Henderson structure. The 2 model-only cells are the SW corner of the W annex, whose real 32.2 roof (raw
points) stands only 2.1 m over the highest DEM there. **The waiver reason in NOTES.md is fair**; update the counts
to 230 lidar-only cells (120 trees, 63 + 6 Hamerschlag, 3 gazebo, the rest crown/shrub/sparse cells).

## Prioritized defects

No HIGH defects: nothing is buried, floating, mis-scaled or missing at the massing level, and the budgets pass.

### MEDIUM

**1. NE entrance: an overhead canopy over an at-grade door is not what the evidence shows best.**
- **Where:** `M_Canopy_N` (`HENDERSON_HOUSE_MASSING`, u 258.4–263.9, v −642.2…−635.8, z 31.05–31.45), its posts,
  fascia and steps in `F_Roof_detail` and the double door with transom in `F_Stone_N_skin` / `F_Stone_N_detail`
  (u 260.85, glass z 28.64–31.44). Renders `ne_canopy.png`, `canopy_close.png`.
- **Evidence:**
  - Lidar: 13–36 points per m² over the whole slab, max 31.4–31.7 and **min 31.1–31.2**: no return below it in any
    cell, which fits a solid deck or a roof equally.
  - Google 3D (headings 151 and 155, ~45° down): a flight of treads is plainly visible at the wall foot directly
    under the NE dormer (u ≈ 259–262), rising toward the stone wall to about the first-floor level. A roof 6.4 m deep
    and 3.3 m over grade would hide the wall foot from that angle. The top-down view shows the stair stripes there
    and no large flat roof.
  - The slab top (31.4) is exactly the first-floor level from NOTES (floor ≈ 31.4), and the 32.2–32.55 level line at
    u 252–256 is ~0.9 m above it (guard-rail height).
  - Taken together this reads as a raised entrance landing / terrace at first-floor level reached by steps, not a
    canopy over a ground-floor door.
- **Fix:** take one more Google 3D look at the NE corner from the N at low altitude (heading ~180–200; the
  canopy area is half hidden by a tree) and decide:
  - If it is a landing: keep the `M_Canopy_N` footprint and top (it fits the lidar), make it a solid block from
    grade to 31.45 with `MAT_Fieldstone` (or `MAT_CastStone`) sides, a paving top, and a 1.0 m rail
    (`MAT_MullionDark`, `cm_collide = 0`) on its free edges; move the entrance door up into the NE dormer bay at the
    first floor (sill 31.45, head ≈ 33.9); add the stair the 3D mesh shows from the walk (28.1–28.6) to the landing;
    drop the two posts and the at-grade door. It stays massing, so it feeds the shadow proxy and the collider.
  - If it is a canopy: keep it, but move the steps outside its footprint where the 3D mesh shows them, and fix
    defect 3.

### LOW

**2. S face window layout is assumed.**
- **Where:** `F_Stone_S_skin` / `F_Upper_S_skin` and their `_detail` (v −652.25 / −651.77).
- **Evidence:** trees hide the S face in every Google view (heading 331 included) and there is no Street View.
- **Fix:** none required. Note it in the manifest; if a photo turns up, check the columns. The brick rows stop at
  u 257.83 (no window at u 260.85 W of the SE box), which is a plausible choice.

**3. The NE door transom runs up into the canopy slab.**
- **Where:** NE door glass at u 260.85, v −642.07, z 28.64–31.44; `M_Canopy_N` soffit at 31.05 spans v −642.2…
  −635.8, so the top 0.39 m of the transom is inside the slab. `canopy_close.png` shows the door ending at the
  soffit.
- **Fix:** only if defect 1 keeps the canopy: lower the transom head to 30.95, or raise the slab's back strip.

**4. Lintel bottoms coplanar with the window-head reveal faces in the fieldstone (43 windows).**
- **Where:** `F_Stone_N_skin` (24), `F_Stone_S_skin` (12), `F_Stone_W_skin` (4), `F_Stone_E_skin` (3):
  `MAT_CastStone` lintel underside against the `MAT_Fieldstone` head face at the window head (z 30.85 and 33.75),
  overlap 0.48 × 0.8 m, normal −Z. Seen from the walk looking up as a flickering strip under each lintel.
- **Fix:** in `facades.py`, start the lintel box 0.01 m above the head (`head + 0.01`) or end the reveal at the
  lintel's outer face so the two faces don't share a plane.

**5. Coplanar cast-stone ledge caps at the 34.58 corners.**
- **Where:** `F_Stone_{N,S,E,W}_detail` (`MAT_CastStone`) top faces at z 34.58 overlap at all four corners.
  Same material, so it only shows as a faint shimmer.
- **Fix:** optional: stop the E/W caps 5 mm short of the N/S ones.

**6. No sign.** No lettering was readable in any Google 3D view. If the export lane finds one (CMU houses often have
a small plaque by the main door), add `SIGN_1` (≤ 48 tris, `cm_collide = 0`) with the wording. Otherwise leave it.

**7. Site items (landscape, not this hero):**
- The timber gazebo + pergola between Henderson and Welch (u ≈ 239–243, v ≈ −634…−638, top 32.9).
- The fence/trellis L north and west of the annex (31.9 returns).
- The hedge or rail line at u 252–256, v −637…−639.
- The trees close to the eaves (SE crown u 266–272, v −650…−657; N tree line v −634…−640). Use
  `tree_hero_clash.py --hero henderson_house --fix` at integration.

## Notes for the export lane

- Verify gate: run `hero.mjs verify henderson_house --accept-iou "<reason>"` with the NOTES.md reason, updated to
  the 230-cell classification above. The roof median miss (0.195) is the DSM max-of-cell bias; leave the roof on
  the points.
- Fix order: decide defect 1 first (it changes the massing, the shadow proxy and the collider), then 3 and 4 in
  `facades.py`. Re-run `facades.py` (it re-execs the massing), `verify --accept-iou …`, `stats`, `export`, `pack`,
  and re-run `renders/review/audit.py`: BURIED must stay empty and there must be no `MAT_CastStone` vs
  `MAT_Fieldstone` COPLANAR line at a window head.
- Budgets have plenty of room (5.4k / 60k tris, collider 3.4k / 16k).
- Integrate (from the workflow notes): after integrating, run
  `cd pipeline && uv run python tree_hero_clash.py --hero henderson_house --fix`, then
  `uv run python build_landscape.py`, re-run the check to 0 unresolved, rebuild and commit the tree fix.
- Manifest `sources`: the three CMU links in NOTES.md.

## Fixes after review (export pass, 2026-12-02)

All fixes are scripted in `src/massing.py` / `src/facades.py` (re-run: `blender -b blender/henderson_house.blend --python
blender/reference/henderson_house/src/facades.py`, which re-execs the massing, adds box UVs at 1 unit = 1 m to every mesh,
verifies and saves). Pre-fix copies: `src/massing_prefix.py.bak`, `src/facades_prefix.py.bak`.

1. **NE entrance (medium) → raised first-floor landing.** One more Google look inside the render lock (viewed only,
   nothing saved; the low 3D obliques at heading 190-200 loaded only tree canopy, so the decision rests on the top-down):
   the top-down shows an **uncovered** flight of treads at the wall foot by the NE dormer, right against Hamerschlag
   House's west wall, and no roof over it. A 6.4 m-deep canopy would hide it. The lidar agrees: returns at 30.2-30.6 at
   u 264-265, v -640.5 and a DSM 1.2-1.3 m over the DEM at u 265, v -638..-639, rising toward the wall, with nothing
   1.5 m over grade further north. The flat 31.4 top is the first-floor level.
   - `M_Canopy_N` is replaced by `M_Landing_N`: the same footprint (u 258.4-263.9, v -642.2..-635.8) and top (31.45),
     now a solid block from below grade with `MAT_Fieldstone` sides and a `MAT_CastStone` top, plus a top strip
     u 263.9-265.3, v -642.2..-641.0 at the stair head.
   - Stair `M_Stair_N_01..18` (massing, so it feeds the collider and shadow proxy) on the landing's E side, u 263.9-265.3:
     19 risers of 0.176 m and 0.289 m treads, rising south from the walk (28.1 at v -635.8) to the landing.
   - The NE door moved up to the first floor in the dormer bay (u 260.85, threshold 31.47, 1.75 m double door, no
     transom); the ground row behind the landing has no openings now (the ground window at u 264.0 is dropped as well).
   - Detail (`F_Roof_detail`, `cm_collide = 0`): a 1.0 m dark guard rail with a mid rail on the landing's N and W edges
     and on the drop to the stair, a sloped handrail on the stair's open E side, and a cast-stone coping on the free
     edges (side runs stop 5 mm short of the runs they meet). The posts, the white fascia and the old at-grade steps are
     gone.
   - The 32.2-32.55 level line at u 252-256 stays unmodelled (hedge or fence, landscape).
2. **S face layout (low):** no change; noted in the manifest `note`.
3. **Transom in the slab (low):** gone with fix 1 (no canopy, no transom).
4. **Lintel/head coplanar (low):** `window()` starts the lintel at head + 0.01. The audit's COPLANAR list no longer has
   a `MAT_CastStone` vs `MAT_Fieldstone` line at a window head.
5. **Ledge caps (low):** the E/W caps stop 5 mm short of the N/S caps' inner faces (`stone_coping(..., ends=True)`). The
   34.58 lines still in the audit are false positives of its world-axis bounding-box test on the 29.2 deg grid; in grid
   G the caps no longer overlap.
6. **Sign (low):** none found; no `SIGN_`.
7. **Site items (low):** left to landscaping and integration (`tree_hero_clash.py --hero henderson_house --fix`).
- Extra: the door thresholds' tops now sit 5 mm over the opening's bottom face (the audit flagged a coplanar
  `MAT_CastStone` / `MAT_Fieldstone` pair at the moved NE door).

Re-run `renders/review/audit.py`: BURIED is empty, all massing volumes are closed (0 non-manifold edges). Renders in
`renders/export/`: `ne_canopy.png` (the landing, stair and rails from the NE walk), `canopy_close.png`, `obl180.png`,
`n_walk.png`.

**Verify** (`hero.mjs verify henderson_house --accept-iou "<reason>"`, ok): `iou_lidar_tolerant` 0.7283 (waived),
`iou_lidar` 0.6007, `iou_osm` 0.7685, roof median 0.195 / p95 0.324 (DSM max-of-cell bias, roof left on the points),
230 lidar-only / 2 model-only cells (unchanged). The waiver reason uses the 230-cell classification above.
**Stats:** 5,792 triangles, 9 materials, glass `MAT_GlassDark`, SHADOW 398 / 3,000, COLLIDER 3,818 (no collapse).
**Pack** (`--glass-id`): `public/models/henderson_house.glb`, 197.2 kB, 8 meshes / 9 primitives, ok.
