# Phipps Center for Sustainable Landscapes (`phipps_csl`): independent fidelity review

Reviewer pass 3, 2026-12-03. I reviewed the model only and changed nothing. The .blend was never saved: the audit,
the coplanar probe and the renders ran from scripts in `renders/review/` (Blender `-b`, no `save_mainfile`). The
render batch and the Chrome session each held a `render-lock.mjs phipps_csl` slot.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are frame B from NOTES.md (TH = −31°,
u WNW → ESE along the bar, −v = the lagoon face): `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`.
Model: `PHIPPS_CSL` in `blender/phipps_csl.blend` (32 mesh objects, 4,860 tris, 11 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify phipps_csl` and `hero.mjs stats phipps_csl`, re-run by me (identical to the facade pass).
- `renders/review/audit.py` (world-space audit of all 32 objects: frame-B bounds, materials, `cm_collide`, `text`,
  degenerate faces, non-manifold massing, glass faces below grade, lidar-only cell classification) →
  `renders/review/audit.txt`; `renders/review/copl.py` (exact coplanar overlaps, 5 cm sampling) → `copl.txt`.
- WORKBENCH renders `renders/review/rv/` (`multi.py`): top-down, 8 obliques (headings 0–315°, 95 m out, 65 m up,
  target W(155, −780)), and eye-level views `lagoon`, `lagoon_w`, `se_entry`, `entry_close`, `east`, `west`,
  `court`, `hill_ne`, `roof`.
- Google Maps 3D (viewed only, nothing saved): top-down at ~70 m, obliques from the SSW, S, WSW (west end), SE
  (looking NW) and NE (looking SW).
- **Published photos** (viewed only, nothing saved). The facade pass had none; these change the verdict on the facades:
  - Wikimedia Commons, Sage Ross, CC BY-SA 3.0, 19 Mar 2013, "Center for Sustainable Landscapes at Phipps
    Conservatory, Pittsburgh, Pennsylvania" **-10** (lagoon face + SE corner from the SE plaza), **-11** (east end
    head-on: wood box, glazed stair, concrete tower, wing entrance), **-12** (panorama from the lagoon boardwalk),
    **-19** (SW corner looking E along the lagoon face), **-1** (SE entrance under the cantilever).
  - Wikimedia Commons, 2015-10-10 **01** (east end from the hill above), **02** (level-3 entrance pavilion and the
    glazed monitor from the hill-side plaza), **03** (level 3 + monitor + tower from the NW ramp).
  - ArchDaily 364575 (The Design Alliance Architects, photos Denmarsh Photography): lead photo of the east end.
  These should go into the manifest `sources` (category page:
  https://commons.wikimedia.org/wiki/Category:Center_for_Sustainable_Landscapes,
  https://www.archdaily.com/364575/center-for-sustainable-landscapes-the-design-alliance-architects).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.03 m, p95 0.19 m, bias 0.00, 0 model-only cells, model max 16.15 vs DSM 16.19. `iou_lidar_tolerant` 0.7676 misses the gate; the NOTES explanation holds: of 387 lidar-only cells my classifier puts 252 as multi-return trees and 15 as DSM-only, all in the 6 m ring; only 4 are inside the outline (crown overhang at the wing's NE corner). The south tree row is plain in Google 3D and in photo -10/-12 (young trees in 2013, a full canopy now). Waiver justified (wording in NOTES). |
| Massing | 4 | Google 3D top-down and obliques match: the 50 m bar with the green roof, the NW rooftop boxes / ERV and the stepped NW arm, the north wing at the upper grade, level 3 with the raised monitor, the SE stair tower. Missing: the level-1 recess under the cantilevered SE corner, and the glazed stair volume between the bar's east end and the tower (defect 2). |
| S facade (lagoon) | 1 | Wrong composition (defect 1). Real: level 2 is a reclaimed-wood box with one continuous ribbon window and a louvred sunshade (the lidar 7.0 "shelf" is that sunshade); level 1 is light grey fibre-cement panel with a clerestory strip and punched windows. Model: a two-storey glass curtain wall with aluminium bands. |
| E facade | 2 | Real (photo -11, 2015-01, ArchDaily): wood box at L2 with a 3-light and a 2-light window, L1 recessed glass storefront with doors and white columns, a full-height glazed stair, a board-formed **concrete** tower, and a concrete north-wing face with a glazed door wall at the stair landing. Model: the curtain wall wrapped 9.55 m round the corner, siding with 1 window per storey, a **white** tower with a slot window, and the wing's east faces in wood siding with windows (defects 2, 3). |
| W / N facades | 2 | W end (photo -19): L1 grey panel with a tall corner window under a tube-edged canopy that wraps from the S face; L2 wood. Model: wood siding at both levels, 2 + 3 windows (defect 5). The N court face (4 + 4 windows in siding) could not be confirmed: the court is a deep concrete-walled light well in the fisheye photos and is hidden from every aerial. |
| Level 3 / monitor | 2 | Photo 2015-02/03: level 3 is a glazed pavilion (full-height glazing between thin mullions on its plaza and roof-garden faces) under a thin, deeply overhanging white flat roof; the monitor is a tall all-glass box with a sloped roof; the entrance is a glazed vestibule on the plaza (north) side, with a "Center for Sustainable Landscapes" lettering band over the doors. Model: white panel skin with punched windows, 1.3 m clerestory on the monitor, no overhang (defect 4). |
| Roofs | 3 | Green roof with paved walks, white rooftop boxes, monitor roof panels agree with Google 3D. Missing: the metal guard rail along the whole bar roof edge (photos -10, -11, 2015-01) (defect 6). The real roof has more paving (a perimeter walk on all four sides of the planted island, a wide terrace at the E end) than the model (defect 8). |
| Ground contact | 4 | Massing and skins reach 0.6–9.3 m below the DEM; entrance sill 0.08 m above the DEM; L3 roof-garden door at 9.05 on the 9.0 roof; W windows 0.75 m above grade. One glazed face is buried: the tower's slot window (defect 7). |
| Model quality (web) | 4 | 4,860 / 60k tris, 11 materials (the pack groups them into ≤ 8 meshes), glass naming ok (`MAT_GlassDark`), no `SIGN_`, SHADOW 176 / 3,000, COLLIDER 3,012 / 16,000, `stats ok`. All 11 massing volumes are closed (0 non-manifold edges), no degenerate faces, all materials backface-culled. Exact coplanar overlaps are only hidden contacts (underground bottoms, mullion/glass backs, bar wall vs rooftop-box sides inside the parapet skin) plus 0.1–0.26 m² of duplicated fascia ends at the SW / SE / NE parapet corners (defect 9). |

## Lidar metrics

`hero.mjs verify phipps_csl` (re-run 2026-12-03; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.19 m | ≤ 1.0 ✔ |
| roof_bias_median | 0.00 m | |
| iou_lidar (raw) | 0.6883 | |
| iou_lidar_tolerant | 0.7676 | gate 0.95 ✘ → `--accept-iou` (trees; 0.996 inside the outline) |
| iou_osm | 0.8368 | |
| cells lidar-only > 1 m | 387 | 252 tree, 66 low < 4 m, 50 "solid" 4–7 m, 15 DSM-only |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 16.15 / 16.19 | |

The 50 "solid" ring cells are the south tree row (u 143–146, v −794, z 5) and the north court (u 144–146,
v −775..−771, 4–7 m above the 0.5 court floor, return spreads 0.7–1.4 m). The court cells are most likely its small
trees, but the fisheye photos show a steel walkway and canopy over part of the court; an export-lane check against
the raw points is optional (not a blocker: 0 model-only cells either way).

## Prioritized defects

### HIGH

**1. The lagoon (south) face is modelled as a two-storey curtain wall. It is a wood-clad level 2 with one ribbon window
over a mostly opaque grey-panel level 1.**
- **Where:** `F_S_Glass`, `F_S_Bands` (`PHIPPS_CSL_FACADE_S`), `F_S_Mullions` (`CURTAIN_DETAIL`), `F_S_Sunshade`
  (`SHADE_DETAIL`); face v −790.55, u 129.6–180.0, z −0.3–9.25. Built by `curtain()` and the `S = Wall(SW, SE, BAR)`
  block in `facades.py` (line ~295–350).
- **Evidence:** photos -10, -12, -19 (and ArchDaily). Proportions scaled on the 8.7 m height (grade 0.3 → roof 9.0)
  and on the 7.0 sunshade that the lidar measures:
  - **Level 2, z ≈ 3.9–9.25:** a reclaimed-barn-wood box (warm grey-brown, horizontal boards), slightly proud of level 1
    (~0.1–0.15 m). One **continuous ribbon window** runs the full length, z ≈ 5.6–7.9, mullions ~1.5 m, blue-grey
    glass. The louvred metal sunshade sits across it at ~7.0, about 1 m deep on outriggers. This is the lidar shelf
    (`M_SunshadeS`), so it stays. Over the last ~6 m at the east end the window drops to ~4.6, a taller corner window
    that turns onto the east face. Wood runs above the ribbon to the thin metal coping at 9.25, and below it
    down to the soffit / floor line.
  - **Level 1, z −0.3–3.9:** light grey-beige fibre-cement panels with open joints. A **clerestory strip** of
    small windows runs just under the wood soffit, z ≈ 2.9–3.7, along most of the face, under a thin tube-edged metal
    canopy at ~2.9 (about 1 m deep). Below it are grouped tall windows (z ≈ 0.7–2.8) in a few places: a long group at
    the W end, a door at about u 136, then pairs at intervals. The rest is opaque panel. The concrete plinth can stay.
  - **SE corner:** level 1 is recessed (~1.5 m) under the cantilevered wood box for the last ~9 m (u ≈ 171–180), with
    a white round column at the corner and one at u ≈ 171. See defect 2.
- **Fix** (`facades.py`, replace the S `curtain()` call):
  - **L1** (z −0.3..3.9): `skin()` in a light grey-beige panel. Reuse `MAT_Concrete`, or add `MAT_FiberCementPanel`
    ~(0.66, 0.64, 0.60). Openings: the clerestory strip at z 2.9–3.7 over u 130.5–170.5 (bays ~1.5 m), a tall group at
    u 130.3–137.5 (z 0.7–2.8), a door u 136.0–137.0 (sill at grade), then 2-light windows (1.6 × 2.1 m) every ~6 m.
    Keep `F_S_Sunshade` only as the 1 m tube-edged canopy at ~2.9 (one blade plus an edge tube) over u 129.6–171.
  - **L2** (z 3.9..9.25): `skin()` in `MAT_WoodCladding`, d 0.15. One opening per bay for the ribbon at z 5.6–7.9 over
    u 130.2–174, and z 4.6–7.9 over u 174–179.6. Glaze it with `fill()` and `MAT_GlassDark` at 1.5 m mullion pitch.
  - Keep `M_SunshadeS` at 6.85–7.05, but split it visually: aluminium outriggers every ~3 m, with slats in
    `SHADE_DETAIL` (`cm_collide = 0`) instead of the solid shelf look. The massing slab can stay as the proxy source.
  - Replace the floor fascia (3.95–4.75) and the roof fascia (8.25–9.25) with a thin 0.12 m metal coping at 9.1–9.25.
    The wood runs to the top.
  - Net tris should fall. No new glass material is needed.

**2. The east end is wrong: missing the level-1 recess under the cantilevered wood box and the glazed stair between
the bar and the tower, and the tower is concrete, not white panel.**
- **Where:** `F_E_Glass`, `F_E_Bands`, `F_E_Siding`, `F_E_Frames` (the 9.55 m curtain-wall wrap on the bar's east end,
  u 180.0, v −790.55..−781, plus siding to v −775.5); `M_StairSE` (u 178.0–180.5, v −775.5..−771.9, z −0.3..14.05,
  `MAT_WhitePanel` walls) and its slot window (in `F_E_Glass`, about v −773.7, z 1.0–13.2). Built by the
  `curtain(E_BAR, 0, WRAP, ...)` call (line ~348) and the "stair tower (white, ...)" block (line ~372) of `facades.py`.
- **Evidence:** photo -11 (head-on), 2015-01, ArchDaily lead, -1:
  - **Bar east end, L2:** the same wood box, from the SE corner to about v −777.4, with a 3-light window
    (~3.0 × 2.3 m, z ≈ 5.6–7.9) near the S corner, and a 2-light window (~1.2 × 2.3 m) toward the N. Each has a thin
    sunshade fin at ~7.0, which is `M_SunshadeE`.
  - **Bar east end, L1:** recessed ~1.5 m. The soffit of the wood box is visible. A white-framed glass storefront with
    a door pair and white round columns at the corners.
  - **Glazed stair:** a full-height glazed stair volume, ~1.9 m wide (v ≈ −777.4..−775.5), from grade to a thin white
    flat roof at ~12.9, between the wood box and the tower.
  - **Tower:** board-formed **grey concrete**, windowless on the east face, with a small anemometer mast on top.
- **Fix:**
  - Delete the `WRAP` curtain wall.
  - Build the east-end L2 as the wood skin with those two windows.
  - Recess the L1 storefront 1.5 m: glazing on the plane u 178.5 for v −790.55..−777.4, and on v −789.05 for u 171–180
    on the south return. Add a wood soffit (`MAT_WoodCladding`, z 3.9) over the recess, and white columns (r 0.15,
    `MAT_WhitePanel`) at W(180, −790.55) and W(171, −790.55). Keep the door pair at grade 0.35.
  - Add the glazed stair: glass on u 180.0, v −777.4..−775.5, z 0.35–12.85, with mullions at 1.2 m and transoms at each
    floor, plus a white 0.2 m roof slab at 12.85–13.05.
  - `M_StairSE`: walls to `MAT_Concrete`, and drop the slot window.
  - The massing / collider stay as they are: the recess can be skin-only, since the collider is render-minus-relief.
    If the player must walk under the cantilever, cut the recess into `M_Bar` too.

### MEDIUM

**3. The north wing's east faces are board-formed concrete with a glazed entrance at the stair landing, not wood siding
with windows.**
- **Where:** `F_E_Siding` / `F_E_Glass` / `F_E_Frames` on the wing faces north of the tower: the
  `for A, B in ... Wall(A, B, WING)` loop at line ~361 (world x −243.95..−244.85, y −750..−737.1, and W(180, −771.9) →
  (−243.95, −750)).
- **Evidence:** photo -11: right of the tower is a plain concrete wall with a glazed door wall (two door pairs,
  ~5.5 m wide, ~3 m tall) at the top of a sandstone stair, about 1.5–2 m above the lower plaza. Above it the concrete
  rises to the upper grade, with the level-3 glazing set back on top. 2015-01 shows the same concrete face with
  glazing.
- **Fix:**
  - Use `MAT_Concrete` for those wing faces.
  - Replace the grade-checked windows with one glazed door wall on the face just N of the tower: v −771.9..−766.4 on
    u 180.0 (or the first world-axis face). Sill at the DEM 1 m outside the face (read with `grade()`), 3.0 m tall,
    with `MAT_MullionSilver` frames and 2 door pairs.
  - The sandstone stair and retaining walls belong to the landscape spec, not the hero.

**4. Level 3 and the monitor should be glass pavilions under a thin overhanging roof, not a white panel box with punched
windows.**
- **Where:** `F_L3_Skin`, `F_L3_Glass`, `F_L3_Bands`, `F_L3_Frames` (`PHIPPS_CSL_LEVEL3`, u 158.4–179.4,
  v −779.45..−766.5, z 8.9–14.4); `M_Level3` and `M_Monitor` walls (`MAT_WhitePanel`). Built by the `UP` / `MON` loops
  at lines ~444–490 of `facades.py`.
- **Evidence:** photos 2015-02 and 2015-03, -11:
  - Level 3 has floor-to-ceiling glazing between thin aluminium mullions (~1.5 m) on its plaza (N) and roof-garden (S)
    faces, on a low concrete base.
  - Its flat roof is a thin white slab that overhangs about 1.0–1.2 m on every side.
  - The monitor is a tall all-glass box with mullions, glazed from the level-3 floor up to its sloped roof on the N
    face, rising above the level-3 roof.
  - The entrance is a single-storey glazed vestibule with its own lower flat roof on the N side, east of the monitor.
    Over its doors runs a lettering band reading "Center for Sustainable Landscapes".
- **Fix:**
  - On the S, N and E faces of `UP`, replace the white skin with glazing at z 9.3–12.5 (1.5 m pitch, transom at ~11.6)
    over a 0.4 m concrete base (`MAT_Concrete`, 8.9–9.3). Keep a white panel only at the corners and on the W face.
  - Add a roof overhang slab: the `UP` polygon offset 1.1 m, z 12.80–12.98, `MAT_WhitePanel` sides and
    `MAT_RoofMembrane` top. Put it in `ROOFS` and keep it collidable.
  - Monitor: glaze all four faces from 12.85 up to the roof line (14.6 N → 16.1 S), and continue its N face glazing down
    to 9.3 where the monitor is flush with the level-3 N wall (y −745.6).
  - Entrance: a glazed door pair on the N face east of the monitor (about x −247, y −745.6; the exact spot needs a
    check against the 2015-02 photo), with a white canopy slab at ~12.0.
  - Add `SIGN_1`: a flat panel ≤ 48 tris over the doors, z ≈ 11.6–12.0, about 3 m wide, with custom property `text` =
    `Center for Sustainable Landscapes` (drawn by the runtime in a real font) and `cm_collide = 0`. In
    `data/signs.json` it could take a dark-on-glass style.
  - Optional (LOW): a 3 m anemometer mast on the tower top (`MAT_MullionSilver`, `cm_collide = 0`).

**5. The west end's level 1 is grey panel with a tall corner window under the wrapped canopy; the model has wood
siding at both levels.**
- **Where:** `F_W_Siding`, `F_W_Glass`, `F_W_Frames` (u 127.4–129.6, v −790.55..−777.4); `WB = Wall(...)` block at line
  ~390.
- **Evidence:** photo -19 (SW corner): level 1 on the W face is the same grey fibre-cement panel as the S face, with a
  tall window (~1.6 × 3 m) at the S corner under the tube-edged canopy that wraps the corner. Level 2 is wood, with at
  most one small window near the top (the photo is cropped). Google 3D (WSW): the level-2 sunshade returns along the W
  face.
- **Fix:** split the W skin at z 3.9. Below it use the L1 panel material with one tall window at v −789.9..−788.3 (z
  0.7–3.7) and the canopy returned 2 m along the W face. Above it keep `MAT_WoodCladding` with 1–2 windows (not 3).
  Extend `M_SunshadeS`'s W overhang into a 2 m return along the W face at 6.85–7.05, only if the raw lidar shows it.
  Otherwise keep the 0.8 m overhang.

**6. No guard rail on the green roof.**
- **Where:** bar roof perimeter, on the parapet at 9.25 (S edge v −790.55, W edge u 129.6, the E end u 180, and the N
  edge where the roof is open to the court).
- **Evidence:** a continuous metal rail ~1.1 m high on the roof edge is plain in photos -10, -11, -12 and 2015-01.
- **Fix:**
  - Add `F_Roof_Rail` in a `PHIPPS_CSL_RAIL_DETAIL` collection: posts 0.05 m every 1.5 m, plus a top rail and a mid
    rail (0.04 × 0.04 m), z 9.25–10.3, in `MAT_MullionSilver`. That is about 2–3k tris for ~130 m of edge. Use a single
    top rail plus posts if the budget matters.
  - Leave it collidable, so the player cannot walk off the roof garden. The collider is at 3k / 16k.
  - Leave the hill side of the wing roof open, where it meets the upper grade.

### LOW

**7. The tower's slot window is 1 m below grade.**
- **Where:** `F_E_Glass` face at u 180.5, v −773.7, z 1.0–13.2. The DEM 0.6 m out is 1.99. This is the `audit.txt`
  `BURIED` line.
- **Fix:** it goes away with defect 2, which drops the slot window. Otherwise start it at the DEM + 0.4 m.

**8. The roof paving under-represents the real layout.**
- **Where:** `R_Roofs` (`PHIPPS_CSL_ROOFS`) and the `MAT_GreenRoof` top of `M_Bar` / `M_NorthWing`.
- **Evidence:** Google 3D top-down shows a paved perimeter walk on all four sides of one long planted island, plus a
  wide paved terrace at the E end in front of level 3. The model has the S walk, one diagonal path, the L3 terrace and
  a strip by the vent.
- **Fix:** add a 1.8 m paved walk along the N parapet (v −778.6..−777.4) and the W parapet (u 129.6–131.4, around the
  rooftop boxes). Widen the E-end terrace to u 170–180, v −790..−780. Same 0.04 m `flat()` slabs: the lidar reads the
  roof flat at 8.96–9.00, so no raised beds.

**9. Duplicated fascia ends at the parapet corners z-fight from above and on the W face.**
- **Where:** `F_S_Bands` against `F_E_Bands` (tops at 9.25 and bottoms at 8.25, 0.18 m² each), against `F_W_Bands`
  (9.25, 0.16 m²), and against `F_W_Siding` (W face, z 8.25–9.25, 0.26 m²); `F_E_Bands` against `F_N_Bands` (9.25 /
  9.0, 0.10 m²). All are in `renders/review/copl.txt`. They come from the "ends run 0.16 m past the corners" rule.
- **Fix:** most of it goes away with defect 1, which removes the bands. For whatever copings remain, stop one of each
  pair at the corner, or offset it by 2 mm.

**10. Monitor roof material.**
- **Where:** `M_Monitor` top (`MAT_SolarPanel`) and the 8 PV modules in `R_Roofs`.
- **Evidence:** Google 3D top-down shows a light blue-grey framed grid, and photo 2015-02 shows light framed panels on
  the sloped roof. It could be PV or glazing.
- **Fix:** keep it. Lighten `MAT_SolarPanel` only if the in-app view reads too dark. Not a blocker.

## Notes for the export lane
- `--accept-iou` reason (unchanged from NOTES): "tree crowns ring the CSL inside the 6 m verify band (south tree row
  3-5 m off the glass face, court planting, hillside crowns); inside the outline the tolerant IoU is 0.996 with 0
  model-only cells". Reword "glass face" to "lagoon face".
- Manifest: `"cmu": false`. Add the Commons and ArchDaily sources above.
- Re-run `hero.mjs verify` after defects 1–4. They only touch skins and the L3 roof overhang. The overhang adds a
  ~1.1 m ring at 12.98 over the 9.0 roof: check `cells_model_only_beyond_1m` stays 0, since lidar at those cells reads
  12.8 if it is real.

## Fixes after review (export pass, 2026-12-03)

Scripts: `src/massing.py` and `src/facades.py` (both re-runnable; the pre-fix versions are `src/*_prereview.py.bak`).
Check renders (WORKBENCH, the reviewer's `renders/review/multi.py`, read-only) are in `renders/fix/`, and the coplanar
probe re-run is in `renders/fix/copl_after_fix.txt`.

| # | Defect | Status | What changed |
|---|---|---|---|
| 1 | Lagoon face as a curtain wall | fixed | Level 1 is now grey `MAT_FiberCementPanel` (new, 0.66/0.64/0.60) over the concrete plinth. It has a 27-bay clerestory strip (2.95–3.7) at u 130.5–170.5, a 4-light tall group at u 130.3–135.8, a 1.2 m door at u 136 (sill on the plinth), and five 2-light windows every 6 m. Under the clerestory a tube-edged canopy (blade, edge tube, outriggers) runs at 2.9. Level 2 is `MAT_WoodCladding` (d 0.17, proud of level 1) with one ribbon window (5.6–7.9, 29 lights) and the taller 4-light corner window (4.6–7.9) at u 174–179.6. `M_SunshadeS` stays as the lidar shelf, dressed with outriggers every ~3 m, six slats on top and a nosing. The floor and roof fascias are gone: the wood runs to 9.1 under a 0.15 m metal coping. |
| 2 | East end | fixed | `M_Bar` is split into `M_BarL1` (level 1, notched: recess u 171–180 to v −789.05, east end to u 178.5) and `M_Bar` (3.9–9.0). The roof, plan and lidar numbers are unchanged. Level 1 has a white-framed storefront on both recess planes with a door pair, a wood soffit at 3.89, and white round columns (r 0.15) at both corners. Level 2 east end is wood with a 3-light and a 2-light window. The WRAP curtain wall is deleted. The glazed stair (u 180, v −777.4..−775.5) runs from grade to 12.85, backed above 9.0 by a new `M_StairGlass` (u 179.3–180; the lidar reads 12.7–14 there), with a white roof edge. `M_StairSE` is now `MAT_Concrete` with no skin and no slot window, and a 3 m anemometer mast sits on top (`MAST_DETAIL`, cm_collide 0). |
| 3 | Wing east faces | fixed | Concrete skin (d 0.05) on all four faces. The face just N of the tower has one glazed door wall: 2 door pairs, 3.0 m tall, sill at the highest DEM grade 1 m out (4.47), plus a landing slab edge. |
| 4 | Level 3 / monitor | fixed, with one change from the review | The review asked for an overhang slab 1.1 m *outside* `UP_PTS`. But the lidar 12.8 surface ends exactly at `UP_PTS` (raw points: 12.77 median in the band u 160–178, v −779.35..−778.35; 8.98 just outside it). So `UP_PTS` is the roof slab's edge, and the glass walls stand 1.0 m *inside* it. `M_Level3` is now the inset plan `L3_IN` (S to v −778.35, W to u 159.5, N to v −771.3, NE diagonal 1 m in) at 8.9–12.65. A new `M_L3Roof` (`UP_PTS`, 12.65–12.85, white edge and soffit, membrane top) overhangs it by 1 m on the S, W, N and NE sides. The E side (stair/tower) and the monitor's N face stay flush. The S, N, NE, E and short faces have full-height glazing (9.3 to the slab) on a 0.4 m concrete base, 1.5 m mullions and a transom at 11.6. The W face is white panel with 2 tall windows. There is a roof-garden door pair on the S face. The main entrance is a glazed door pair on the NE diagonal, recessed under the overhang, with **`SIGN_1`** above it: a 3.6 × 0.4 m panel, 10 tris, `text` = "Center for Sustainable Landscapes", cm_collide 0, `MAT_SignPanel`. The monitor's N face is glazed from 9.3 to 14.5. Its S, E and W faces are glazed from the slab up to the sloped roof. The roof is unchanged: median 0.03, p95 0.19, 0 model-only cells. |
| 5 | West end | fixed | Level 1 is panel with the tall corner window (v −789.9..−788.3, 0.7–2.8) plus a clerestory light, and the canopy returns 2 m. Level 2 is wood with 2 windows. Raw lidar shows no 2 m sunshade return on the W face, so the 0.8 m overhang stays. |
| 6 | No roof rail | fixed | `F_Roof_Rail` in `PHIPPS_CSL_ROOF_RAIL`: 0.05 m posts at ≤ 1.5 m, plus a top rail (10.25–10.3) and a mid rail on the 9.25 coping, mitred, 1,034 tris. It runs along the W, S and E bar edges, the court edges (bar N face, wing W face and NW edge, and the wing N edge where the grade is below ~7) and the wing's E edge N of level 3. The hill side is open. It is collidable: the new `MAT_RailAluminium` has "rail" in its name, so the collider keeps it as a non-relief part. The collection is not `_DETAIL`, because a `_DETAIL` collection would drop it from the collider. |
| 7 | Tower slot window buried | fixed | Removed with #2. |
| 8 | Roof paving | fixed | New paving: a W walk (u 129.85–131.65), a N walk (v −779.2..−777.65, u 141.5–158.5), and a widened E terrace (u 170–179.75, v −789.8..−778.4, L-shaped, joined to the L3 terrace). The S walk now stops at u 170. All are 0.04 m slabs that abut and do not overlap. |
| 9 | Duplicated coping ends | fixed | All parapet copings are now mitred bands along polylines (the bar W/S/E edges; the court, wing and E faces; closed rings on the rooftop boxes and the tower), so no two copings overlap. The coplanar probe re-run lists no coping pairs. Two new overlaps the probe found (the wing door-landing top against the reveal sill, and the plinth top under the lagoon door) were fixed. The remaining entries are hidden contacts: underground bottoms, the 8.9–9.0 massing strips behind skins or glass, and the 8.9 base bottoms. Some are false positives from the probe comparing plane offsets ~357 m from the origin. |
| 10 | Monitor roof material | kept | As the review suggested. |

After the fixes:
- `hero.mjs verify`: roof median 0.03 m, p95 0.19 m, bias 0.00, `cells_model_only_beyond_1m` 0, `iou_lidar_tolerant` 0.7688. The gate passes with `--accept-iou` (reason as in NOTES, "lagoon face"). `model_max_z` 17.2 is the mast tip; the DSM max is 16.19.
- `hero.mjs stats`: 5,678 tris, 42 objects, 14 materials, SHADOW 240 / 3,000, COLLIDER 4,408 / 16,000 (not collapsed), glass naming ok, `SIGN_1` ok.
- Pack: `public/models/phipps_csl.glb`, 195.3 kB, 8 meshes, 13 primitives, 5,668 tris, `pack.json` ok.
- Manifest `data/heroes/phipps_csl.json`: `"cmu": false`, 3 viewpoints (lagoon face, SE entrance, plaza entrance), the Commons, ArchDaily, Architectural Record, PSU, Phipps and SITES sources, `hideProcedural` [] (no other OSM building inside the outline).
- Left for integration: `uv run --project pipeline python pipeline/tree_hero_clash.py --hero phipps_csl --fix`, then `uv run python build_landscape.py` in pipeline/, re-check, and commit the tree fix. Expect the south tree row (crowns over the 7.0 shelf) and the court planting.
