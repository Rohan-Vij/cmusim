# 4615 Filmore St.: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it. Every probe and render ran in
Blender `-b` from scripts that never call `save_mainfile`, so the .blend is untouched. Scripts, all in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification (adapted
  from the winthrop_4638 review). Output: `audit.txt`, `lidar_only.json`.
- `ptres.py`: raw lidar returns against the model top, binned 0.5 m in G.
- `walls.py`: wall-face, mansard, cornice and chimney returns per face (plain python on `ref.json`).
- `normals.py`: skin / massing side-face normals.
- `multi.py`: WORKBENCH renders.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `filmore_4615`).

Frame: grid G from NOTES.md. Origin (-223.29, 44.043), rotated +5.79°. +u = E, +v = N (the street front faces -v onto
Filmore St), `h = Z - 4.45`. Model: `FILMORE_4615` in `blender/filmore_4615.blend` (`src/massing.py` + `src/facades.py`),
27 mesh objects, 4,620 tris, 8 materials, no signs.

Evidence used:
- `hero.mjs verify filmore_4615 --accept-iou "<the NOTES waiver>"` and `hero.mjs stats filmore_4615`, re-run: identical
  to the facade pass.
- Raw lidar (`ref.json`, 20,877 returns) profiled in G: wall faces, mansard faces, front cornice, chimney tops, and every
  return under the model's plan against the model top.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain): `top`; 8 obliques `obl000`..`obl315` (24 m out,
  24 m up; the number is the world heading the camera looks toward); eye level `front`, `front_sw`, `front_se`, `entry`,
  `east`, `west`, `rear`, `deck`, `eaves`.
- Google Street View, viewed only (nothing saved or traced): Nov 2024 `ughDNDSw87NZxkqbi_GlZA` (head-on, heading 355) and
  `rVrjoAWd299EgFw05n6SGg` (from the SE, heading 315: front + E wall). Google Maps 3D from the N (camera ~40 m up,
  heading 178) for the rear.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | **Roof:** 1,433 raw roof returns against the model top give median \|r\| 0.042 m (the p95 of 1.96 m is wall-face and deck returns caught by the edge bins, not roof error). **Mansards:** S face returns p50 v -1.49 at h 9–10.8, the model face is at -1.49 at mid height; N face p50 8.17, model ~8.08. **Cornice:** lidar front edge v -1.97, top p50 8.48, model -2.00 / 8.55. **Chimneys:** W tops 12.33 / 12.36 vs model 12.27 / 12.30; E tops 12.50 / 12.53 (single high returns, next 12.38) vs 12.33. **Walls:** the brick skins sit 0.07–0.14 m outside the measured wall faces on S, N and E (defect 3); W matches. |
| Massing | 5 | One prism with near-vertical front and rear mansards, a very low ridge along u (ridge v 3.26 h 11.21, lidar fit median 0.03), four side-wall chimneys, side walls in brick up to the roof (no side mansard), rear deck at h 4.76. All confirmed by the lidar and by both Street View panos (the SE pano shows the E wall rising in brick to the roof with the EF chimney at the front third). |
| S (front) elevation | 4 | Matches the head-on pano: 4 bays at u 1.06 / 2.98 / 4.70 / 6.23 (pano measure 1.08 / 2.94 / 4.72 / 6.34), door in bay 2, grilles on the lower halves of the three first-floor windows, cream hooded lintels and sills, coach lamp + mailbox E of the door, stoop landing with 4 steps down to the W and a black rail, grilled basement window under bay 1 behind the steps, louvred vent under bay 4, dentil/bracket cornice, SE downspout. Dormers: single at u 1.85 (pano ~1.8), paired at u 5.45 (pano ~5.3, ~1.8 wide). **Misses:** the door is brick-coloured instead of the bright red paint (defect 4); the lintel tops are a low peak, the real ones are a scalloped/pedimented cast hood (acceptable at this budget). |
| E elevation | 4 | SE pano: blank red brick on the front two thirds with a small window low near the rear (behind the evergreen), the EF chimney breast at the front third, cornice returns at both corners, SE downspout. The model's windows at v 7.25 on two floors are plausible; the upper one is hidden by the tree. |
| W elevation | 3 | Not visible (2.9 m gap to 311 S. Craig St). The model is blind brick with the two chimneys (ASSUMED, stated in NOTES). 11 lidar wall returns give p50 u -0.46; the W skin is at -0.47, which is right. |
| N (rear) elevation | 3 | Google 3D from the N: two dormers in the rear mansard, the wider at the E (model: u 5.00 / 1.90 m and u 1.45 / 1.50 m; 3D measure ~5.3 and ~1.5), a tall opening at about u 4.5 on the second floor (model deck door at 4.30), a window to the W, and the deck below. The deck matches the lidar (floor 4.76, rail top 5.64 vs 5.5–5.7). The 3D mesh also shows posts / a structure running N into the yard from the deck (the stair), which is not modelled (defect 6). Ground-floor openings are ASSUMED. |
| Roofs | 4 | Low coated roof with side copings, top curbs on both mansards, 4 capped chimneys and 2 vent pipes. **Misses:** the chimney caps are coplanar with the chimney tops and z-fight from above (defect 1); the slate mansards are the same mid grey as the membrane, so from above the two read as one surface (defect 5). |
| Ground contact | 5 | `BURIED` list empty: no glass face below grade on the east-falling sidewalk. Every skin and massing bottom is 0.3–1.1 m under the DEM; `F_Entry` (stoop, deck posts) 0.19–0.21 m under; the rails and posts in `F_Entry_detail` sit on the DEM (±0.01). Stoop landing at h 1.35, door sill on it. |
| Model quality (web) | 4 | 4,620 / 60k tris, 8 materials, `MAT_Glass` is the only glass (double-sided), all opaque materials back-face culled. SHADOW 156 / 3,000, COLLIDER 2,416 / 16,000. All 8 massing volumes closed (0 non-manifold edges, positive volume), no degenerate faces, no inward skin normals. Detail objects have `cm_collide = 0`. Coplanar cross-material pairs at the window heads and chimney caps (defects 1, 2). |
| Signs | n/a | No legible wording on the house in Street View (the "Filmore St" sign is on the curb pole, not the building). No `SIGN_` panel is correct. |

## Lidar metrics

`hero.mjs verify filmore_4615 --accept-iou "<NOTES waiver>"` (re-run 2026-12-11; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.042 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.073 m | ≤ 1.0 ✔ |
| roof_bias_median | -0.042 m | |
| iou_lidar (raw) | 0.3846 | |
| iou_lidar_tolerant | **0.5556** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ (explained below) |
| iou_osm | 0.6129 | |
| cells lidar-only > 1 m | 104 | none inside the footprint |
| cells model-only > 1 m | 0 | 0 ✔ |
| model_max_z / dsm_max | 16.78 / 16.46 | E chimneys (h 12.33); the raw max return there is h 12.53 = Z 16.98 |

**The IoU miss is not the house.** My own classification of the 104 lidar-only cells (`renders/review/lidar_only.json`)
puts every one of them in the 6 m ring, none inside the footprint:
- 38 fall inside the OSM outline of 311 S. Craig St (neighbour), plus 4 "solid" cells at u -2.9..-3.6 on its E wall line
  (u -3.3) and 21 DSM-only cells (no class-1 returns) in the empty gap: the DSM smear of its 13.7 m roof edge;
- 35 multi-return (tree) cells: the street tree in front and the evergreen E of the house;
- 3 solid cells at u -0.2..3.8, v -4.4..-5.5, h 5.8–9.8 (10 returns at u 2.9 v -4.4 with 0.38 m spread): the timber
  utility pole at the curb (u ~3.0, v ~-4) and the street-tree trunk/crown edge;
- 3 low cells (h 2.5–3.4): the fence/hedge at (7.5, 11.3) and two under the evergreen.

This agrees with the NOTES waiver (its "64 neighbour smear / 40 trees / 1 fence" split counts the gap cells and the pole
differently, but the conclusion is the same). The export pass must pass the same `--accept-iou` reason. Optionally add
"and the curb utility pole (u ~3, v -4.4)" to it.

## Prioritized defects

No HIGH defects. Nothing is buried, floating, mis-scaled by more than 0.15 m or missing at the massing level, and every
budget passes.

### MEDIUM

**1. Chimney caps are coplanar with the chimney tops (visible z-fighting from above), and the E chimneys are ~0.1 m low.**
- **Where:** the cast-stone caps in `F_Roof_detail` (`FILMORE_4615_TRIM_DETAIL`) have their top face exactly on the top
  face of `M_Chimney_WF` (Z 16.72), `M_Chimney_WR` (16.75), `M_Chimney_EF` (16.78) and `M_Chimney_ER` (16.78), overlaps
  1.0–1.5 × 0.65–1.15 m (`audit.txt` COPLANAR lines). Chimneys at G (-0.18, 0.29), (-0.06, 5.55), (6.98, 1.21),
  (7.12, 6.03).
- **Evidence:** the `top` and `obl*` renders show jagged red/cream patches on every cap. Lidar: the E chimneys' highest
  returns are h 12.50 / 12.53 with the next ones 12.38 / 12.38 (pots or flue liners); the W ones top out at 12.33 / 12.36.
- **Fix** (`massing.py` / `facades.py`): stop each `M_Chimney_*` 0.03 m below the cap top (or raise the cap top 0.03 m
  over the massing top), so the cap alone carries the top face. While there, raise the E caps' top to h ~12.40 (Z 16.85)
  and the W caps' to ~12.33, which keeps them at or below the lidar. Optional: a short pot pair on EF / ER.

**2. Window lintel bottoms are coplanar with the opening head soffits (z-fighting at every window head).**
- **Where:** `F_S_detail` lintels (`MAT_CastStone`, -Z faces) on `F_S_skin` head reveals (`MAT_BrickRed`): 16 pairs, e.g.
  u 1.06, v -1.67, Z 8.72 (h 4.27), overlap 0.11 × 0.86 m; the same on the second floor. `F_N_detail` / `F_N_skin` 6
  pairs (e.g. u 6.00, v 8.30, Z 8.72); `F_E_detail` / `F_E_skin` 2 pairs (u 7.35, v 7.25).
- **Evidence:** `audit.txt` COPLANAR. Looking up from the sidewalk (`eaves`, `entry` renders) the head soffit is in view
  on every front window.
- **Fix:** in `facades.py`, stop the lintel box at the skin face (do not run it into the reveal), or set its bottom 0.01 m
  above the opening head. Re-run `audit.py`: the Z 8.72 (and second-floor head) COPLANAR lines must be gone.

### LOW

**3. The S, N and E brick skins sit 0.07–0.14 m outside the measured wall faces.**
- **Where:** `F_S_skin` face at v -1.71 (massing `M_Main` -1.62), `F_N_skin` at 8.29 (massing 8.20), `F_E_skin` at 7.34
  (massing 7.25). `F_W_skin` at -0.47 is right.
- **Evidence** (`walls.py`): S wall returns (105, u 0.5–6.8, h 1.5–7.8) p50 v **-1.57** (IQR -1.66..-1.48); N (33) p50
  **8.20**; E (42) p50 u **7.27**; W (11) p50 u **-0.46**. The skins are built 0.09 m proud of massing lines that already
  sit on the lidar faces.
- **Effect:** the house reads 0.16 m deeper and 0.07 m wider than measured, the front cornice projects 0.29 m from the
  brick instead of ~0.40 m, and the collider stands ~0.1 m into the sidewalk.
- **Fix:** build the S, N and E skins inward from the massing wall (skin face on the massing plane: S -1.62, N 8.20,
  E 7.25), or move those massing walls in by 0.09 m. Keep the cornice (v -2.00 / 8.75), the mansard base and the top
  roof as they are. Openings, lintels, sills, grilles, lamp, mailbox and the stoop follow the skin face. Re-run verify
  (the roof metrics should not move).

**4. The front door is brick-coloured.**
- **Where:** the panelled door in `F_S_skin` / `F_S_detail` at u 2.98, h 1.35–3.65 (`MAT_BrickRed`).
- **Evidence:** both panos show a bright red painted door that stands out clearly from the brick; in the `front` and
  `entry` renders it disappears into the wall.
- **Fix:** give the leaf the shared `MAT_PaintRed` (used by other heroes; ~0.55, 0.10, 0.08). A 9th material is fine
  for the pack (winthrop_4638 packed 10 materials into 8 meshes); check `pack.json`.

**5. Mansard slate and top membrane are the same grey.**
- **Where:** `MAT_Slate` (0.52, 0.53, 0.52) on `M_Main` mansard faces and the dormer cheeks in `F_Roofs`;
  `MAT_RoofMembraneGrey` (0.50, 0.50, 0.49) on the top.
- **Evidence:** the head-on pano shows a pale silver-grey fish-scale slate, clearly lighter than the brick and with a
  scale texture; in `obl000` / `obl180` the mansard and top roof merge into one surface.
- **Fix (optional):** lighten `MAT_Slate` to ~0.62 grey with a slight blue cast, or darken the membrane to ~0.42. Only
  `MAT_Slate` is specific to this look; if it is shared with other heroes, prefer changing the membrane colour here.

**6. Rear deck stair missing.**
- **Where:** N of / W of `M_RearDeck` (u 2.25–7.00, v 8.18–9.95, h 4.51–4.76).
- **Evidence:** Google 3D from the N shows posts and a narrow structure running N into the yard from the deck; the
  lidar has only sparse returns W of the deck (NOTES), so the run is unresolved.
- **Fix:** none required; keep it out of the collider if added (a flight down to the yard at u ~2.3–3.2 would be the
  likely run, `cm_collide = 0`). State in the manifest note that the rear stair is not modelled.

**7. Same-material coplanar pairs (no visible effect, no fix needed).** `M_RearDeck` / `F_Entry` (`MAT_WoodDeck`, deck
rim), dormer skins / dormer details (`MAT_TrimOlive`, cap bottoms at Z 13.5), `F_S_skin` / `F_S_detail` basement sill
(`MAT_CastStone`, Z 5.52). The pack merges per material, so these do not flicker.

**8. Site items (landscape / integration, not this hero):** the curb utility pole at about G (3.0, -4.2) with the
"Filmore St" street sign and overhead wires; the black iron fence along the E lawn; the street tree and the evergreen
(run `tree_hero_clash.py --hero filmore_4615` at integration: the evergreen crown at u 8–14 comes within ~1 m of the E
wall and the street tree crown overhangs the stoop).

## Notes for the export lane

- **Verify:** pass the same `--accept-iou` reason as NOTES (all 104 lidar-only cells are neighbour smear, trees and the
  pole; none inside the footprint; model-only 0).
- **Fix order:** 1 and 2 (minutes), then 4, then 3 (skin inset; re-check the stoop and lamp/mailbox follow), 5 if wanted.
- **Re-run, in order:** `facades.py` (re-execs the massing), `verify`, `stats`, `export`, `pack`, then
  `renders/review/audit.py`: BURIED must stay empty and the cap and lintel COPLANAR lines must be gone.
- **Manifest:** name "4615 Filmore St.", CMU-owned per the brief; `sources`: USGS 3DEP 2024 lidar (Google imagery is
  reference only); note "rear ground floor, W wall and deck stair assumed / not modelled"; viewpoint across Filmore St at
  about G (3.4, -12), world (-218.7, 32.4), looking N.

## Fixes after review (export pass)

All fixes are in the re-runnable scripts (`src/massing.py`, `src/facades.py`). The pre-fix versions are
`src/*_preexport.py.bak` and `src/_pre_export.blend.bak`.

- **Chimney caps z-fighting (medium): fixed.** Each cast cap now ends `CAP_UP` = 0.03 m above its brick shaft, so only
  the cap has a top face. The E shafts were raised to h 12.37, giving cap tops of h 12.40 (Z 16.85). The W cap tops are
  12.30 and 12.33.
- **Window-head z-fighting (medium): fixed.** Lintels and sills now start at the skin face (`w0 = W.off`), so their
  bottoms no longer overlap the brick head soffit. The hooded lintel block leaves its bottom face to the wider fillet
  below it, which also removes the same-material double face.
- **Skins outside the lidar walls (low): fixed.** The massing is now two parts. `M_Main` is the brick body, set back
  `SKIN_OFF` = 0.09 m on S / N / E (`BODY_S/N/E` = -1.53 / 8.11 / 7.16) up to the cornice top. `M_Mansard` is the
  mansard and roof on the measured lines (base S -1.62 / N 8.20, u -0.38..7.25, top roof unchanged). The brick skins now
  sit on the lidar lines: S -1.62, N 8.20, E 7.25, W -0.47 (unchanged). The front cornice now projects 0.38 m from the
  brick (to v -2.00). Above the cornice top, the E gable end is the `M_Mansard` end cap at u 7.25. The cornice returns
  end 0.04 m past the side skins, and the stoop, deck posts and brackets follow the new skin faces.
- **Front door colour (low): fixed.** The leaf and panels use `MAT_PaintRed` (0.55, 0.10, 0.08). The unseen rear doors
  use `MAT_TrimOlive`. That makes 9 materials, and pack is ok (8 meshes, 9 primitives).
- **Slate vs membrane (low): fixed.** `MAT_Slate` is lightened to (0.62, 0.63, 0.63), a pale silver-grey slate that
  reads apart from the 0.50 membrane.
- **Deck stair (low): not modelled**, as the review allows. The manifest note says that the rear stair, the rear
  ground floor and the W wall are assumed or not modelled.
- **Same-material coplanar pairs (low):** left as they are (no visible flicker).
- **Site items (low):** left to integration (`tree_hero_clash.py --hero filmore_4615`, `data/tree_overrides.json`).
  The pole is named in the `--accept-iou` reason.

Checks after the fixes:
- `renders/review/audit.py` (`audit_after_fix.txt`) has no BURIED lines. Its COPLANAR test boxes each face in world
  axes, so on this house (rotated 5.79 deg) it still flags faces that only share an edge: the lintel / soffit lines
  at Z 8.72 and the copings. `src/coplanar_check.py` runs the same test in the building grid. It finds no
  different-material overlap that can be seen. The only different-material pair left is a 0.02 m strip between the
  `M_Main` top and the cornice block tops at the cornice top, sealed under the `M_Mansard` base. The rest are
  same-material slivers: deck rim, water-table ends.
- Workbench renders in `renders/fix/` (front, entry, obl045, top, east), made under the render lock: red door,
  clean lintel heads and caps, and the lighter mansard.
- `hero.mjs verify --accept-iou` (same waiver, recounted: 63 neighbour, 35 trees, 3 pole / street-tree edge, 3
  hedge / fence):
  - Tolerant IoU 0.5556; the 0.97 target is missed only on cells outside the footprint.
  - Roof median 0.042 m, p95 0.073 m. Model-only cells 0. Gate passed.
- `hero.mjs stats`: 4,605 triangles, 9 materials, SHADOW 160 / 3000, COLLIDER 2,403 / 16000 (not collapsed). ok.
- `hero.mjs export` and `pack --glass-id` give `public/models/filmore_4615.glb`: 149.4 kB, 8 meshes, 9 primitives,
  4,605 triangles, `pack.json` ok.
- Manifest `data/heroes/filmore_4615.json`:
  - hideProcedural is empty (no other OSM way overlaps the house).
  - Three eye-level viewpoints: across Filmore St, from the SE lawn and from the SW gap.
  - Sources are the lidar and the CMU building notes.
