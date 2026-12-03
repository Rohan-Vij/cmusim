# Resnik House: independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; the massing and facade passes were done). I reviewed the model only and
changed nothing in it. The .blend was never saved: every probe and render ran from scratch scripts in Blender `-b`
with no `save_mainfile`. The scripts are `renders/review/audit.py` (object audit, coplanar scan, lidar-only
classification) and `renders/review/multi.py` (renders). Every render and the Chrome session held a
`render-lock.mjs` slot.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are grid G from NOTES.md (TH = −15.9°):
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`. Model: `RESNIK_HOUSE` in `blender/resnik_house.blend`
(134 mesh objects, 15,615 tris, 7 materials, 1 sign), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify resnik_house` and `hero.mjs stats resnik_house`, re-run by me. Both are identical to the facade pass.
- `renders/review/audit.py`:
  - G bounds of all 134 objects, plus bottom vertices against the DEM
  - massing closure: 18 volumes, 0 non-manifold edges, all with positive volume
  - a coplanar scan across objects (≤ 5 mm, normals within 2.5°)
  - material culling
  - a re-run of verify's two masks that sorts each of the 439 lidar-only cells by neighbour polygon, return count,
    vertical spread and height (`renders/review/lidar_only.json`)
- DSM − DEM grids over the West Wing gap (u 472–494, v −158…−128) and the wing's NW corner (u 520–534, v −122…−113).
- WORKBENCH renders in `renders/review/` (REF hidden except terrain):
  - `top`, plus 8 obliques `obl000`…`obl315`. Each is 115 m out and 85 m up, looking at G (523, −134); the number is
    the world heading the camera looks toward. (`top` comes out rotated 180°, so south is up.)
  - Eye-level views: `s_walk`, `s_walk_w`, `s_tower`, `se_plaza`, `e_oct`, `ne_pav`, `n_stadium`, `nw_pav`, `w_gap`
    and `sw_corner`.
  - The thin diagonal streaks on walls and terrain in some views are WORKBENCH shadow-volume artifacts from the
    single-sided skins. They do not appear in the facade pass's EEVEE renders (`renders/fac_*.png`).
- Google Maps, viewed only and nothing saved:
  - satellite top-down at 110 m
  - 3D obliques looking N (h0), S (h180) and W (h270)
  - Street View, **Nov 2017**: the south-walk pano at G ≈ (516, −153.5), h16/h40 at pitch 15–35, and the SE plaza
    pano at G ≈ (566, −160), h320
  - Street View, **Jun 2013**: the SW pano at G ≈ (487.7, −153.6), h60

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.07 m, p95 0.247, bias −0.07, 0 model-only cells, model max 36.22 against DSM 36.2. IoU tolerant 0.794 is below the 0.95 gate, but the waiver is fully explained (see Lidar metrics): every lidar-only cell is Tartan's Pavilion, a tree, a stadium mast or edge smear, and none is a missing Resnik volume. |
| Massing | 4 | The bar, hip-roofed west pavilion, gabled north wing, octagon with its hip roof and lantern, cross-gabled NE pavilion, round tower and RTU all match the top-down, the h0/h180/h270 obliques and the lidar. Two gaps: the 4.5 m brick screen wall off the SW corner is missing (defect 2), and the two "posts" over the round tower are round flues, not 1 m square posts (defect 4). |
| South facade (walk) | 3 | 9 bays on the right axes, the French-window ground floor on a stone base, the string course, 3 punched floors, the attic row of wide windows, the west stair curtain over its door and the cafe drum with "Café" all match the 2017 and 2013 panos. But the floor-4 sill string course (28.1–28.3) and the brick pilasters of the floor-4/attic zone are missing (defect 1), the ground floor lacks its brick piers (defect 5), and the middle bay is one 3-lite window instead of a window with two sidelights (defect 6). |
| East / octagon (plaza) | 3 | The bay placement, ground-floor doors and French windows (the De Fer double door on SE), floor bands, top storey and lantern are right. But the tall glazed bays are flat grids in the wall plane; in the 2017 plaza pano they are three-sided projecting oriel bays with narrow side lights (defect 3). |
| North (stadium side) | 4 | The bar N face over Tartan's Pavilion (9 bays on floors 2–4 and the attic), the wing's N gable with its stair curtain, and the NE pavilion all agree with the h180 oblique. The plain ground storey is right because procedural Tartan's Pavilion covers it. Defect 1 applies here too if the N face has the same string course, but I could only see it from the air. |
| West (West Wing gap) | 3 | The west pavilion's N stair curtain + door, its hip-roofed set-back storey and the W face windows look right. The screen wall that closes the gap at the S line is missing (defect 2). |
| Roofs | 4 | Grey standing seam on the hips and gables with ridge and hip caps, the membrane bar roof with two rows of vents (the satellite shows the same two rows), and the glazed octagonal lantern with radial ribs all match the top-down. The round-tower stacks are square boxes (defect 4). |
| Ground contact | 4 | Every skin and massing volume is buried 0.4–2.0 m below the DEM. Doors start at grade + 0.02 and French-window sills sit on the base course at 17.35 (the DEM is 16.8–17.0), which matches the panos. The only exception is the round-tower porch mullions, which float up to 4 cm (defect 8). |
| Model quality (web) | 5 | 15,615 / 60k tris and 7 materials. The opaque materials all have `use_backface_culling = True`; `MAT_Glass` is double-sided, and glass naming is ok. `SIGN_1` is a 10-tri panel with `text` = "Café" and `cm_collide = 0`. SHADOW 342 / 3,000, COLLIDER 9,895 / 16,000. The massing is closed and faces outward. Coplanar pairs are only same-material overlaps or 1 cm strips (defect 7). |

## Lidar metrics

`hero.mjs verify resnik_house` (re-run 2026-12-02, identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.07 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.247 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.07 m | |
| iou_lidar (raw) | 0.7109 | |
| iou_lidar_tolerant | **0.794** | ≥ 0.95 gate ✘, needs `--accept-iou` |
| iou_osm | 0.9006 | |
| cells lidar-only > 1 m | 439 | see below |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 36.22 / 36.2 | |

My classification of the 439 lidar-only cells (`renders/review/lidar_only.json`):

| class | ring (≤ 6 m outside) | inside OSM |
|---|---|---|
| inside Tartan's Pavilion (way/1000419332) | 199 | 0 |
| multi-return / spread > 1.5 m (trees) | 142 | 4 |
| solid > 4 m | 52 | 1 |
| low (2.5–4 m above DEM) | 34 | 0 |
| DSM only, no class-1 points | 7 | 0 |

The 53 "solid > 4 m" cells break down as follows:
- **South-walk trees:** 45 cells at v −148.2…−151.6, u 486.8…530.2, z 20.8–22.1 (4.1–5.3 m), spread 0.3–1.5 m. These
  are the dense small round crowns in the 2017 pano. One of them (u 495.8, v −148.9, z 25.3) lies inside the OSM
  outline, because OSM runs 2 m S of the wall there.
- **Tartan's Pavilion roof just outside its polygon:** 3 cells at u 526.5…528.7, v −119…−118.3, z 21.6. The DSM
  is a flat 4.6–4.7 m roof right up to v −119.
- **Gesling Stadium light mast:** 2 cells at (528.2, −116.8) and (528.5, −117.7), z 36.4–37.5.
- **Trees E of the NE pavilion:** 4 cells at u 556–559, v −120…−118.

The low class is the same tree row plus Tartan's eave strip at v −131. Fixing defect 2 adds about 3–5 real cells at
u 484–489, v −147…−148. **The waiver in NOTES.md is fair as written.**

Worst roof cells: all are ≤ 0.52 m.
- The connector / octagon-roof junction at G ≈ (541.5, −137.9): model 33.70 against lidar 34.22.
- The west pavilion hip at G ≈ (494.1, −135.8): model 34.74 against lidar 35.17.
- The bar roof by the vents at G ≈ (502.0, −141.8): model 33.15 against lidar 33.57.

That is hip-edge and vent sampling, so there is nothing to fix.

## Prioritized defects

No HIGH defects. The massing is lidar-exact and nothing is buried or floating at a door.

### MEDIUM

**1. The bar is missing the floor-4 sill string course and the brick pilasters of the floor-4/attic zone.**
- **Where:**
  - `F_BarS_skin` / `F_BarS_detail`: u 489.9–533.25, v −146.95 (skin face −147.10).
  - Probably also `F_BarN_*` (v −132.6) and the `BarW_top` / `BarE_top` / `Conn_S` walls, which carry `barband`.
  - Renders: `obl000.png`, `sw_corner.png`.
- **Evidence:**
  - Street View, Nov 2017, from G ≈ (516, −153.5), h40 at pitch 30. Above the 21.3 string course there are two
    punched floors. A strong projecting course with a deep shadow line runs across the full width directly under the
    floor-4 windows. Then come floor 4, the cornice under the attic, and the attic row.
  - In the zone between that course and the cornice, flat brick pilasters (lighter vertical strips about 0.5 m wide)
    stand midway between the window axes.
  - The model has the floor-4 windows at 28.30–29.75 and the 30.05–30.45 band, but no course at 28.1 and no pilasters.
    The face therefore reads as one undivided 3-storey field.
  - West Wing, the mirror-image twin, records the same course in its notes: "a string course 28.10-28.30 that also
    serves as the floor-4 sill line". The twins should match.
- **Fix** (`facades.py`):
  - In `finish()` where `barband=True`, add `band(W, 28.10, 28.30, 0.10, ext + cx(0.10))`.
  - On `BarS` (and `BarN`, after checking the N face in the h180 oblique), add pilasters at u = 502.04 + 3.875 k
    (k = 0…7, midway between the `BAYS`) and at the bar ends: 0.55 m wide, `OFF − 0.01 … OFF + 0.05`,
    z 28.30–30.05, `MAT_BuffBrick`. Skip any pilaster that would cut a hole, such as the stair curtain at u 492.5–496.1.
  - About +400 tris.

**2. The brick screen wall off the SW corner (West Wing gap, S line) is missing.**
- **Where:** W of the bar SW corner, from `F_BarS_ledge_skin` (u 489.05, v −147.1) west to about u 484.5, along
  v ≈ −147.3. World about (427.0, −274.0) → (431.4, −275.3). Render: `w_gap.png` (the gap is open at the S line).
- **Evidence:**
  - Street View, Jun 2013, from G (487.7, −153.6), h60. A free-standing buff-brick wall about 4.5 m tall, with a
    cast-stone cap and a mid band, runs W from the bar's SW corner in the plane of the S face. Its top steps up by
    about 0.4 m near the building.
  - DSM − DEM at v −146…−150: 3.3–4.6 m at u 485–488 and 4.0–4.9 m at u 475–478, with 0.0–1.7 m between them
    (u 479–484). So there are two wall runs with an opening between them.
  - The West Wing lane already models the W run (`Screen_SE`, ending in a pier at u 478.6 in its frame). The run
    attached to Resnik is unmodelled.
- **Fix:**
  - Add `F_ScreenSW_skin` (+ `_detail`) to `RESNIK_HOUSE_FACADE_W`: u 484.5–489.2, v −147.50…−147.10 (0.40 m thick),
    z grade − 0.4 → 21.40.
  - Add a cast-stone cap at 21.25–21.50, proud 0.05 each side, and a band at 19.3–19.45.
  - End it in a 0.7 × 0.7 m pier at u 484.5–485.2.
  - Keep it in the collider: no `cm_collide = 0` on the skin.
  - Before modelling, check West Wing's `Screen_SE` end (u 478.6) so the two runs leave the opening at u ≈ 479–484
    and do not overlap.
  - Re-run verify. `cells_model_only_beyond_1m` must stay 0.

**3. The octagon's tall glazed bays are flat grids; the real ones are projecting three-sided oriel bays.**
- **Where:** the `curtain()` bays on `F_Oct_{NE,E,SE,S,SW}_skin` / `_detail`, 3.3 m wide, z 21.75–29.85, on the
  octagon faces (apothem 10.0 around (548.5, −139.8)). Renders: `se_plaza.png`, `e_oct.png`, `obl000.png`.
- **Evidence:**
  - Street View, Nov 2017, SE plaza, h320. Each glazed bay on the S, SE and E faces stands proud of the brick as a
    canted bay: a wide white-gridded front (about 4 columns × 7 rows) flanked by two narrow side lights that return
    to the wall at about 45°. It has a white cap just under the top-storey windows and a sill on a stone band at the
    string course.
  - The Google 3D h0 and h270 obliques show the same bays casting side shadows.
  - The model's flat grid sits 0.04 m proud of the massing, so the octagon reads as a smooth drum instead of the
    faceted, bay-studded mass that is the building's signature from the plaza.
- **Fix** (`facades.py`, the octagon block):
  - Keep the 3.3 m hole. Build each bay as a front glazed plane 2.3 m wide at `w = OFF + 0.55`, plus two side planes
    from the front edges back to the hole edges (`MAT_Glass`).
  - Add white `MAT_WhiteMetal` mullions on all three planes, keeping the 4 × 7 grid on the front and 1 column on
    each side.
  - Add a cap box over the bay footprint at 29.85–30.05 (`MAT_WhiteMetal`) and a cast-stone corbel/sill at
    21.55–21.75.
  - Mark the bay objects `cm_collide = 0`, or keep them in the collider (they are only 0.55 m deep).
  - The bay projects 0.55 m, inside the 1 m tolerance, so `cells_model_only_beyond_1m` should stay 0. Re-run verify.
  - Optionally apply the same treatment to the wing's and west pavilion's stair curtains, but only if Street View
    shows them projecting. The 2013 SW pano shows the S-face stair curtain nearly flush, with a white frame, so
    leave that one.

### LOW

**4. The two "posts" over the round tower are round metal flues (stacks), not 1 m square frame posts.**
- **Where:** `M_RT_PostW` (u 535.0–536.0) and `M_RT_PostE` (u 538.0–539.0), v −146.3…−145.3, z 27.5–34.95,
  `MAT_MetalPanel`.
- **Evidence:** Street View, Nov 2017, h40: two cylindrical grey stacks rise from a boxy housing on the tower deck
  against the bar wall, each with an angled cap. This settles the open question in NOTES.md.
- **Fix:** replace the boxes with 12-sided cylinders of r 0.40, centred at (535.5, −145.8) and (538.5, −145.8), to
  34.95. Give each a 0.06 m collar at the top. Keep them in `RESNIK_HOUSE_MASSING` so the shadow still has them.
  Leave `M_RT_Beam` as is; the photo shows a housing there.

**5. The bar's ground floor lacks its brick piers.**
- **Where:** `F_BarS_skin`, z 17.35–21.30, between the French windows (each about 1.55 m at the `BAYS` axes).
- **Evidence:** Street View, Nov 2017, h16/h40. Each French window sits between flat brick piers about 0.8 m wide.
  The piers have vertical joints and banded (rusticated) coursing, and are slightly proud of the panel wall. NOTES.md
  already lists this as open.
- **Fix:** add pier boxes 0.75 m wide either side of each French surround, `OFF − 0.01 … OFF + 0.05`, z
  Z_BASE–21.30, `MAT_BuffBrick`. Optionally add 2 thin `MAT_CastStone` reglets per pier, at 18.6 and 19.9. About +350 tris.

**6. The middle bay is one 2.3 m 3-lite window; the real one is a window flanked by two narrow sidelights.**
- **Where:** `F_BarS_skin` / `F_BarS_detail` at u = MID = 515.60, floors 2–4 (`floors_punched(..., 2.30, lites=3)`),
  and the same call on the N face.
- **Evidence:** Street View, Nov 2017: on floors 2–4 the centre bay has a normal 2-lite window with a separate narrow
  (≈ 0.35 m) sidelight on each side, divided by ≈ 0.25 m brick piers, under one lintel.
- **Fix:** in place of the 2.30 m window, call `punched(1.15)` at MID plus two `punched(0.35, lites=1, sill=False,
  lintel=False)` at MID ± 0.95. Run one lintel box over u MID − 1.25…MID + 1.25.

**7. Coplanar faces.** Only minor:
- `F_BarS_skin` / `F_BarS_detail` and `F_BarN_*`: at the French-window head (z 20.70) the surround-head box's bottom
  overlaps the skin's reveal soffit on a 1 cm strip, at `w` OFF − 0.01…OFF. The same holds for the `punched` lintels.
  Start the head boxes at `OFF` instead of `OFF − 0.01`.
- `M_Oct_Upper` against the `F_Roof_detail` hip caps (both `MAT_MetalRoof`), and `F_BarS_ledge_skin` against
  `F_BarS_skin` at u 489.55 (both `MAT_BuffBrick`). These are same material, so no visible flicker; leave them.

**8. The round-tower porch mullions float 2–4 cm above the DEM.**
- **Where:** `F_Tower_6_detail`, `F_Tower_8_detail` and `F_Tower_11_detail` (the porch mullions), with bottom z
  16.94–17.01 at u 537–540, v −151.2…−147.8.
- **Fix:** start the porch mullions at `w.g(s) − 0.05` per facet instead of the facet mid ground `zgr`.

**9. Sign style.** `SIGN_1` ("Café", u 535.55–537.75, v −151.8, z 20.83–21.50) is red script on a grey fascia in the
2017 pano. Integrate needs a `data/signs.json` style (red, script-like). It may have been renamed since 2017; check
current imagery before integrate.

**10. Uncertain: the octagon top-storey set-back.** In the 2017 plaza pano the top storey looks only slightly set back
from the bay caps. The model sets it back 1.7 m (apothem 10.0 → 8.3), at the lidar ledge at 30.45. The roof residual
around the octagon is ≤ 0.3 m, so the lidar supports the model. Keep it, but if defect 3 is done, look again from
the plaza in EEVEE to check that the cornice ledge does not read as too deep.

## Notes for the export lane

- The verify gate needs the waiver. Suggested wording: `--accept-iou "199 of 439 lidar-only cells are Tartan's
  Pavilion (way/1000419332, separate procedural building in the 6 m ring), about 200 are south-walk and NE trees,
  2 are Gesling light masts; no missing Resnik volume (review: renders/review/lidar_only.json)"`.
- Do defects 1–3 together in `facades.py` (plus a small stack change in `massing.py` for defect 4), then re-run
  `hero.mjs verify`, `stats`, `export` and `pack`. Budgets have plenty of room: about +2k tris against 60k.
- Coordinate defect 2 with the West Wing lane's `Screen_SE` wall so the two runs don't overlap.
- Manifest `sources`: the 4 published links in NOTES.md. The architect (Michael Dennis, unconfirmed) stays out of
  the manifest unless a source names Resnik directly.

## Fixes after review

Export pass, 2026-12-02. All fixes are scripted in `src/massing.py` and `src/facades.py` (re-run
`blender -b blender/resnik_house.blend --python blender/reference/resnik_house/src/facades.py`, which re-execs the massing).
Box UVs (1 unit = 1 m) are re-applied to every mesh by `facades.py`.

| # | Defect | Fix |
|---|---|---|
| 1 | Floor-4 sill course / pilasters | `finish(barband=True)` adds `band(28.10–28.30, proj 0.10)` on BarS, BarN, BarE_top and Conn_S; the floor-4 windows on those walls drop their own sill (the course is the sill). BarS gets 0.55 m brick pilasters at 28.30–30.05 midway between all bays (u 498.16 … 529.16) and at both bar ends. BarN gets the course only: its pilasters are not confirmed from the ground. |
| 2 | SW screen wall | `F_ScreenSW_skin/_detail` in `RESNIK_HOUSE_FACADE_W`: u 484.5–489.1, v −147.10…−147.50, grade − 0.4 → 21.25, cast-stone cap 21.25–21.50, mid band 19.30–19.45 on both faces, end pier 0.7 × 0.7 m at u 484.5–485.2 with its own cap to 21.55. Collides. West Wing's `Screen_SE` ends at u 478.1 in this grid, so the runs do not overlap and the 478–484.5 opening stays. |
| 3 | Octagon oriel bays | New `oriel()`: the 3.3 m hole stays; a 2.3 m front glass plane at w = OFF + 0.55 with a 4 × 7 white grid, two angled side lights back to the hole edges with 6 transoms each, a white cap 29.85–30.05 and a cast-stone sill / corbel 21.55–21.75 (trapezoid prisms), white jambs. Used on Oct NE, E, SE, S, SW. |
| 4 | Tower flues | `M_RT_PostW/E` are now 12-sided cylinders r 0.40 at (535.5, −145.8) / (538.5, −145.8) to 34.75, plus `M_RT_CollarW/E` (r 0.46, 34.75–34.95). Still in `RESNIK_HOUSE_MASSING` (shadow source). |
| 5 | Ground-floor piers | 0.75 m `MAT_BuffBrick` piers (OFF − 0.01 … OFF + 0.05, Z_BASE–21.30) either side of each BarS French window surround. Reglets skipped. |
| 6 | Middle bay | New `mid_bay()`: 1.15 m 2-lite window + 0.35 m 1-lite sidelights at MID ± 0.95 (0.20 m brick piers), one sill (MID ± 1.20) and one lintel (MID ± 1.25), on BarS and BarN, floors 2–4. |
| 7 | 1 cm coplanar strips | `punched()` lintels and `french()` heads now start at w = OFF. Same-material pairs left as the review advised. |
| 8 | Porch mullions float | Tower porch mullions start at `min(w.g(0), zgr) − 0.05` per facet. |
| 9 | Café sign style | Not a model change: left for integrate (`data/signs.json`, red script; confirm the current wording). |
| 10 | Octagon set-back | Kept as is (lidar supports it). With the oriels in, the plaza view (`renders/fix/se_plaza.png`) reads fine. |

Check renders (WORKBENCH, under the render lock): `renders/fix/s_walk.png`, `se_plaza.png`, `sw_corner.png`,
`s_tower.png`.

`hero.mjs verify` after the fixes: roof median |r| 0.07 m, p95 0.247 m, bias −0.07, IoU raw 0.7142, **tolerant 0.7973**,
IoU OSM 0.8967, lidar-only 432 (was 439: the screen wall covers 7 cells), **model-only 0**, model max 36.22 / DSM 36.2.
The IoU gate is waived at export with `--accept-iou` (reason below).

`hero.mjs stats` after the fixes: 138 mesh objects, 17,035 tris (60k budget), 7 materials, glass naming ok, `SIGN_1`
ok, SHADOW 494 / 3,000, COLLIDER 10,801 / 16,000 (no collapse decimation).
