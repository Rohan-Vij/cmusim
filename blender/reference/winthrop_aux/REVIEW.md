# Winthrop St. outbuilding: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model. I only reviewed it and changed nothing in it. Every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification. Adapted from
  the henry_4612 review (grid G with no origin, 4.5°). Output in `audit.txt` and `lidar_only.json`.
- `wall_returns.py`: raw lidar wall-face returns per wall, roof-level returns outside the plan, and the diagonal edge
  (python, reads `ref.json`).
- `multi.py`: WORKBENCH renders (top, 8 obliques at 28 m out / 24 m up, 10 eye-level views).
- `door_base.py`: two close renders of the N door and step against `REF_terrain`.
- `probe.py`: dumps the faces of one object inside a grid-G box.
- `verify_review.json`: my re-run of `hero.py verify` (no waiver). `hero.mjs stats` was re-run too, and it is unchanged.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `winthrop_aux`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: no origin offset,
rotated +4.5°, so `u = x cos + y sin` and `v = −x sin + y cos`. +u is E, away from Spring Way. +v is N, toward
Winthrop St. The model is `WINTHROP_AUX` in `blender/winthrop_aux.blend`, built by `src/massing.py` and `src/facades.py`.
It has 12 mesh objects, 1,745 tris, 8 materials and 0 signs.

## Does it still exist? Yes

- The USGS 3DEP 2024 lidar has a flat roof and parapet over the whole plan: 655 roof returns at z 6.78–7.50 inside
  the outline, and wall-face returns on the W, N and E walls.
- Google Maps satellite and 3D (imagery ©2026) show the same chamfered flat roof, labelled "4626-4628", with the
  three light skylights, the orange hatch by the E parapet, the aerial boom and the white coping rim all round.
- The demolished outbuilding in this neighbourhood is a different building: **way/543159683**, 1.4 m W of this one
  (defect 1).

## Evidence used

- `hero.py verify` (no waiver) and `hero.mjs stats`, re-run. Both match the facade pass.
- `audit.py`:
  - 2 massing volumes, 0 non-manifold edges, both with positive volume. 0 degenerate faces. 0 buried glass faces.
  - The coplanar list is under defects 4 and 5. Two hits are false positives: the world-axis bounding boxes overlap
    on the rotated plan, but the faces do not.
- Raw lidar with `wall_returns.py`, wall-face returns at z 1.6–6.8:
  - W wall: 59 returns, median u −165.48 against the skin at −165.50.
  - N wall: 113 returns, median v 89.84 (p75 89.91, p95 89.99) against the skin at 90.10.
  - E wall: 83 returns, median u −153.27. Bushes along the E wall contaminate these, so I can't judge that wall.
- Google Maps, Dec 2026. I only looked; nothing was saved or traced.
  - Satellite top-down at 40–50 m scale, plus 3D obliques looking N and W. The walls barely show in the 3D views, so I
    used them for the roof only.
  - Street View, Nov 2020, pano `KfkfIl8vx-4IvaHvAIQqOA`, heading 86: the W wall head-on.
  - Street View, Nov 2020, pano `znEXo5vBpC3VNcgqmGmXLA`, heading 110–118, fov 25–75: the N wall and the NW corner.
  - Street View, Nov 2020, pano `JhEU25UHFlAZkDX9VtKvdg`, heading 45: the W wall from the SW.
  - There is no newer Street View that shows the building. Trees hide it from Filmore St.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | **Roof:** residual median 0.09 m, p95 0.21 m, bias +0.01 m. Coping 7.42–7.50 against parapet returns p50 7.43–7.48. Aerial top 10.30 against returns 10.25–10.38. 0 model-only cells. **W wall:** the skin sits on the wall-face returns (−165.50 against −165.48). **N wall:** the skin is about 0.15 m proud of the wall-face returns (defect 3). The E wall can't be judged (bushes). |
| Massing | 5 | One flat-roofed block with a parapet. The W, N and E walls are square in G and the S side is one long diagonal from the SW corner to the E wall. The Google top-down shows exactly this chamfered shape. Wall height 7.1–7.9 m over grade. |
| W elevation (Spring Way) | 4 | Both Spring Way panos match: blank common brick, light metal coping, and one small dark window 52 % of the way from the N end (pano: 55 %). The window sits at z 3.00–3.70; the SW pano puts it at about 2.9–3.6, so it agrees. The creeper mass covers the N half, with stems down to the base just S of the window and a thin vine at about 82 %, as modelled. Lost a point for a small dark lump on the parapet at about v 81–82, visible above the coping in both panos and not modelled (defect 6). The ivy is olive, but it was red in Nov 2020; that is a seasonal choice and NOTES says so. |
| N elevation | 4 | At fov 25 the NW pano shows three segmental-arched 1-over-1 upper windows with dark frames: one far E and two near the NW corner, with an iron grille under the middle one. The ratios of the spacings match the model (0.43 against 0.47). A light painted steel lintel spans about 1.9–5.0 m from the NW corner (model 2.05–5.55), at about 3.15 m (model 3.05–3.30). There is a corbel and dentil band under the coping. Lost a point for the buried door and step (defect 2). A dark horizontal fixture between the E and middle upper windows is missing (defect 6). |
| E wall + S diagonal | 3 | Never seen in any imagery; the trees, the yards and 4633 Filmore St hide them. Two upper windows on the E wall and a blank diagonal are reasonable guesses, and NOTES marks them ASSUMED. |
| Roofs | 5 | Dark membrane, a light coping ring all round, and three skylight curbs in a column on the W half at (−163, 87), (−162.5, 84) and (−162.5, 80.5). The orange hatch is by the E parapet at v 84.5. A yagi mast stands N of centre. All of it matches the 2026 top-down and the oblique, and the lidar confirms the aerial height. |
| Ground contact | 3 | Every skin is buried 0.35–1.5 m, and no glass reaches grade (the bay sill at 0.75 sits 0.30 m over the DEM). **But** the N door threshold (0.35) and the whole concrete step (0.09–0.35) are at or below `REF_terrain` (0.35–0.46 at the step front). The terrain cuts across the foot of the door leaf and the step can't be seen (`door_base.png`, `door_side.png`; defect 2). |
| Model quality (web) | 4 | 1,745 / 60k tris. Glass naming is OK: `MAT_Glass` is the only material without back-face culling. SHADOW is 44 / 3,000 and COLLIDER 1,108 / 16,000. 8 materials, the same as the pack's 8-mesh cap. Every detail object has `cm_collide = 0`. No signs, which is right: the building has no lettering. Two small coplanar overlaps can show (defects 4 and 5). |

## Lidar metrics

I re-ran `hero.py verify winthrop_aux` on 2026-12-11 without the waiver. The result is identical to the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.09 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.21 m | ≤ 1.0 ✔ |
| roof_bias_median | +0.01 m | |
| iou_lidar (raw) | 0.4921 | |
| iou_lidar_tolerant | **0.6413** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.7564 | |
| cells lidar-only > 1 m | 113 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 10.30 / 11.30 | dsm max is the canopy over the diagonal |

I classified the lidar-only cells myself (`audit.py`, `lidar_only.json`):

| Count | What | Where |
|---|---|---|
| 72 | multi-return tree cells | ring around the building |
| 21 | the neighbouring house way/543159689 (4633 Filmore St) | SSE |
| 14 | single-return "solid" cells, 4–13 m | see the breakdown below |
| 6 | low cells under 4 m | decks and sheds across Spring Way at v 93–94, and an E-yard shed at u −150.6, v 87 |

The 14 solid cells:
- the crown at 13.4 m over the SW corner;
- trees S of the diagonal at u −160..−159, v 72–74 (5.6–8.6 m);
- the N eave of way/543159689 or the trees at u −154..−152, v 77–79 (5.6–7.4 m, past its OSM outline);
- the E-yard bushes at u −152..−149, v 86.

None of them is part of this building. Inside the plan, every return above 7.8 m is either canopy (11.7–12.4 m over
the SW corner) or the aerial.

**The IoU waiver is fair.** The builder's waiver text in NOTES.md stays accurate.

## Prioritized defects

### HIGH

**1. Phantom procedural box way/543159683 stands 1.4 m off the W wall, in the Spring Way parking.**
- **Where:** `public/data/buildings.json` has way/543159683 (no name, `building=yes`) as an `outline` part:
  - bottom −0.385, wall top 5.915, flat roof;
  - world corners (−177.88, 64.85), (−172.48, 65.41), (−172.79, 68.42), (−178.18, 67.86);
  - in grid G: u −172.3..−166.8, v 78.6..81.8.
  
  This puts a 6.3 m box squarely in front of the S-centre of the W elevation, the only public face of this hero, and
  it would hide the window and the creeper from Spring Way.
- **Evidence:**
  - The 2024 lidar has no return above 1.5 m in u −172..−167, v 78–82, apart from one 1.6 m point.
  - The 2026 Google top-down shows asphalt and parking-bay lines there.
  - Street View (Nov 2020, both Spring Way panos) shows parking bays 3–4 in front of the wall with nothing between.

  It is demolished, or was never more than a carport or slab.
- **Fix:** this is not a model change. way/543159683 is not part of this building, so it belongs in the integrate
  step: drop it in `data/overrides.json`. Suggested note: "demolished: no lidar returns > 1.5 m over the outline
  (USGS 2024), parking bays in Google 2026 top-down and Street View 2020". If the orchestrator prefers a lane-local
  fix, the fallback is `node scripts/hero.mjs manifest winthrop_aux --hide way/543159683` with the same note. Do not
  integrate this hero without one of the two.

### MEDIUM

**2. The N door threshold and concrete step are buried in the terrain.**
- **Where:** `F_N_skin` (`WINTHROP_AUX_FACADE_N`):
  - The door opening is u −164.85..−163.95, z 0.35..2.60. The leaf is in `F_N_skin` and `F_N_detail`.
  - The `MAT_Concrete` step is u −164.95..−163.85, v 90.10..90.45, z 0.09..0.35.
  - `REF_terrain` (vertices at `x0 + i·cell`, the same convention `verify_against_lidar.py` uses) is 0.35 / 0.46 at
    the step's front corners and 0.43 at the door sill line.
  
  So the step is entirely underground, and the terrain cuts 0.08 m across the foot of the leaf (`door_base.png`,
  `door_side.png`). In the sim this reads as a door sunk into the ground with no step.
- **Cause:** two things.
  - `facades.py` `door(W, S(-163.95), S(-164.85), 0.35, 2.60)` hard-codes the threshold at 0.35.
  - `dem_at()` samples the DEM with a half-cell shift (`(x - x0) / c - 0.5`), whereas `REF_terrain` and verify put
    cell centres at `x0 + i·c`. At the NW corner the shift reads grade 0.14–0.29 where the terrain is 0.23–0.43.
- **Fix:**
  1. In `facades.py` `dem_at()`, drop the `- 0.5` on `fx` and `fy`.
  2. Set the N door threshold from grade rather than a constant: `zs = max(W.grade(a), W.grade(b)) + 0.15`, about
     0.61. Keep the head at 2.60 or raise it by the same amount; the soldier head and the 0.22 m brick head follow `zt`.
  3. Re-run, then probe with `renders/review/probe.py -- F_N_skin -165 -163.5 90 90.6 -1 0.8`. The step top should
     sit 0.10–0.20 m over the terrain.
  4. While there, check that the bay sill (0.75) still clears the corrected grade (0.45) and that the ivy stem bottoms
     in `F_W_detail` / `F_N_detail` don't end above grade. They are 0.0–0.08 m over it now.

### LOW

**3. The N wall skin is about 0.15 m proud of the real wall face.**
- **Where:**
  - `M_Main` / `M_Parapet` N face at v 90.00.
  - `F_N_skin` at v 90.10, the N bands in `F_N_detail` at 90.13, and the coping in `R_Coping` to 90.15.
  - The N wall-face lidar returns are 113 points at z 2.4–6.4, with median v 89.84 and p95 89.99.
  - On the W wall, by contrast, the skin sits on the returns.
- **Fix:** optional. Move `WN` in `massing.py` to 89.85 so the skin lands at about 89.95, then re-run `facades.py`
  and verify. The roof-edge maxima (89.80–90.10) allow it. Skip it if the export lane wants no massing change; 0.15 m
  will not show.

**4. The steel lintel is only 5 mm proud of the brick at its bearings.**
- **Where:** `F_N_skin`, `MAT_MetalCoping`, front face at v 90.105 against the brick skin at v 90.10. Its ends (for
  example u −159.85..−159.65, z 3.05–3.30) lie over brick, so the coplanar scan flags them, and they will flicker at
  distance.
- **Fix:** bring the lintel front to v 90.13 (OFF + 0.03), or cut the brick behind the lintel's full length.

**5. The arched ground-floor window's sill top is coplanar with the bottom of its brick reveal.**
- **Where:** `F_N_detail` (`MAT_Concrete`) and `F_N_skin` (`MAT_Brick`), both at z 1.30, u about −158.1..−157.1,
  v 90.01–90.15. It shows as a speckled sill top from above.
- **Fix:** raise the sill top by 0.01, or stop the reveal's bottom face where the sill begins.

**6. Two small items seen in Street View are not modelled.**
- **(a)** A small dark lump on the W parapet, about 0.3–0.5 m above the coping, at v ≈ 81–82, possibly a vent
  hood or gooseneck. Both Spring Way panos show it at the same place (55 % from the N end head-on; mid-wall from the
  SW).
- **(b)** A dark horizontal fixture on the N wall, about 1.5 m long, at head height (z ≈ 6.0), between the E and
  middle upper windows (u ≈ −160.5): a light bar or conduit.
- **Fix:** optional. Add each as a small `MAT_TrimDark` box in `WINTHROP_AUX_TRIM_DETAIL` (`cm_collide = 0`).

## Fixes after review (export pass, 2026-12-11)

All fixes are in `src/facades.py` and `src/massing.py` and re-run with
`blender -b blender/winthrop_aux.blend --python blender/reference/winthrop_aux/src/facades.py`.
The pre-fix copies are `src/*_preexport.py.bak`.

| Defect | Severity | Fix |
|---|---|---|
| Demolished way/543159683 drawn 1.4 m in front of the W wall | high | Not a model change. Hidden through the manifest (`hideProcedural: ["way/543159683"]`, reason in the manifest `note`). I re-checked the lidar: its outline is flat ground (DSM - DEM < 0.7 m) except the E-edge cells next to this W wall (2.6-3.3 m: creeper or a parked van), nowhere near its 6.3 m box. The integrate step may move the hide to `data/overrides.json` instead. |
| N door threshold and step under the terrain | medium | `dem_at()` no longer subtracts 0.5 cell, so it matches REF_terrain and verify. `door()` puts the threshold 0.15 m over the higher jamb grade: grade 0.36/0.46, threshold 0.61, head 2.86. The step runs from grade - 0.15 to 0.61. `renders/export/door_base.png` and `door_side.png` show the step on the ground. Bay grade is 0.44-0.47, so the 0.75 sill is still about 0.3 m clear. Ivy base points now go 0.10 m into the ground at their own spot. The NW-corner N creeper now starts at the ground, not at 0.4. |
| N brick skin 0.15 m N of the wall returns | low | `WN = 89.85` in massing.py, so the skin is at 89.95 (returns median 89.84, p95 89.99). |
| Lintel face 5 mm in front of the brick | low | Lintel and bearing ends now come out to OFF + 0.03 (3 cm proud), with a top face. |
| Sill top coplanar with the reveal floor | low | Holes with a sill (sash windows and the glazed bay) no longer get a reveal floor, because the sill covers it. Probe at u -158.2..-157: no MAT_Brick horizontal face at 1.2-1.4 remains in F_N_skin. |
| Unmodelled vent hood and N fixture | low | `R_VentHood` (MAT_TrimDark, 0.45 x 0.45 x 0.40 m on the W coping at v 81.3-81.75) and a 1.5 m dark bar on the N wall at z 5.92-6.08, u -161.25..-159.75. Both are TRIM_DETAIL with `cm_collide = 0`. |

After the fixes:
- `hero.mjs verify` with the same waiver gives roof median 0.09, p95 0.21, model-only cells beyond 1 m 0, IoU tolerant 0.6413 (waived) and 113 lidar-only cells.
- `hero.mjs stats` gives 1,753 triangles, 8 materials, shadow 44, collider 1,119 (no collapse).
- Pack gives `public/models/winthrop_aux.glb`: 66 kB, 8 primitives, 1,753 triangles, collider 1,117, shadow 44, ok.
