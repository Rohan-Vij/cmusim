# William Pitt Union (`william_pitt_union`, OSM way/154245869): independent fidelity review

Reviewer pass 3, 2026-12-12. I did not build this model and I changed nothing in it. The .blend was never saved: every check
ran headless (`blender -b`) from read-only scripts in `renders/review/`, and none of them calls `save_mainfile`. The renders and
the Chrome session each held a `render-lock.mjs` slot (`william_pitt_union`), and both slots were released afterwards.
Plan numbers use the NOTES.md frame L: origin (−790, −180), 43.55°, u toward the NE (Bigelow), v toward the NW (Fifth Ave).
Model: `WILLIAM_PITT_UNION` in `blender/william_pitt_union.blend`, with 134 mesh objects, 31,772 tris and 11 materials. Not CMU (`cmu:false`).

Evidence (all in `renders/review/`):
- `hero.py verify` without the waiver (`verify_nowaiver.json`) and `hero.py stats` (`stats.json`).
- `audit.py` → `audit.txt`. It covers:
  - the inventory and massing closure (all 33 volumes are closed and have positive volume, with no degenerate faces);
  - a same-facing coplanar scan;
  - glass-over-opaque gaps;
  - the real collider built in memory with `kit/proxies.build_all`, and walk profiles to every door on it;
  - glass bottoms against the surface in front of them, and ground contact;
  - a 72-heading × 19-height × 5-offset see-through probe (0 back-face first hits).
- `probe_cop.py`: a targeted probe of the skylight-rib and threshold coplanar faces.
- `multi.py`: WORKBENCH renders with backface culling on.
  - A top-down view (rendered with north at the bottom) and 8 obliques at 45° steps.
  - Eye-level views: `fifth`, `portico`, `portico_obl`, `bigelow`, `porch_ne`, `bigelow_n`, `forbes`, `forbes_ent`,
    `se_terrace`, `west_door`, `quad` and `ne_terrace_s`.
  - `court`, `roof` and `cornice`.
- Street View, looked at only and never saved:
  - Oct 2024 from Fifth Ave / Gallagher Plaza, heading 136, wide and at 25° fov: the NW face and the portico.
  - Sep 2022 from the Bigelow lawn plaza, heading 226: the NE face and the Lower Lounge porch.
  - Google 3D did not frame the building this session: the tiles kept centring on the Cathedral of Learning. The massing pass's 7 Google
    3D obliques remain the 3D evidence.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof residual median 0.07 m, p95 0.37 m, bias −0.04 over 1,360 cells. 0 model-only cells. Model max 52.55 against DSM 53.01 (elevator overrun). The published 10 storeys / 121 ft fit the 7.15 main floor + 9 × 3.456 m + cornice. Tolerant IoU 0.9374 misses the gate; the waiver holds (see "Lidar metrics"). |
| Massing / silhouette | 4 | The C-plan slab with its light court, the NE recess, the penthouse group, the one-storey NE wing with the sloped porch canopy, the flanking terraces, the NW portico, the SE projection and the low SW block with two hipped skylights all read right in the obliques. Street View agrees on the slab proportions and the portico width. Off: the 12.2 m `M_ServiceCourtSW` box against Bruce Hall is a blank brick cube of uncertain ownership (defect 7). |
| Facades | 4 | Matches the Street View NW face: 5 pair stacks with stone surrounds, 2 slots between the central three, a 10th-floor sill course and a string course under the 8th floor, tall main-floor windows under flat arches either side of the portico, and the portico's 4 round columns, 3 door bays and entablature. Matches the NE face: arched 7th-floor bays over a balcony with oculi, single-light outer stacks, slots, the wing's grille transoms over the dark canopy, and the storefront. Deducted for three things. The quad-side (SW) elevations are blank brick (defect 3). The 2nd floor and the string course above the portico do not match Street View (defect 4). The limestone SE projection has red-brick flat arches (defect 6). |
| Roofs & ground contact | 4 | Roof levels fit the lidar, and the cornice, coping, modillions, penthouses, hatches and both glazed hips are present. Every object's base reaches the DEM: skins start 0.30 m below the lowest grade on each face, and steps and decks sit on grade. No door floats or is buried (all door glass bottoms within 0.12 m of the surface in front). Deducted because the court skylight's west ribs lie in the glass plane (defect 2). |
| Entrances & street | 4 | All four modelled doors can be reached on the exported collider (table below). The main portico walk on its centre axis climbs 0.06 / 0.15 / 0.15 / 0.15 m to the 7.15 deck and stops at the door. Deducted for three things. Handrail posts that collide sit on the axes of the two side portico doors and the Bigelow centre line, so a straight walk there stops at the first riser (defect 8). The assumed west door half faces a 1.4 m slot behind `M_ServiceCourtSW` (defect 5). The 6.7 SE terrace has no way up (noted in NOTES; landscape hand-off). |
| Model quality | 3 | Budgets pass: 31,772 / 60k tris, SHADOW 572 / 3,000, COLLIDER 15,254 / 16,000, glass naming ok, every mesh has UVs, and the massing is closed. But 1,626 m² of window glass (510 faces) lies 2.0 cm in front of solid, uncut massing walls, so it z-fights from about 180 m (defect 1). There are also coplanar cross-material slivers (defects 2, 9 and 10), and 11 materials give 11 draws after pack (defect 11). |
| Signs | — | None modelled. That is correct: Street View shows a plain portico frieze, and the banners are temporary. |

## Lidar metrics (re-run, no waiver)

- `roof_residual_median_abs` 0.07, `roof_residual_p95_abs` 0.37, `roof_bias_median` −0.04.
- `iou_lidar_tolerant` 0.9374, `iou_lidar` 0.8808, `iou_osm` 0.8357.
- `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 278.
- `gate_missed`: iou only.

The waiver text in `hero/verify.json` holds:
- The lidar-only cells are the neighbours inside the 6 m band: Bruce Hall, the link way/535897008 and McCormick Hall.
- The rest are the Bigelow-lawn and Forbes street trees, as `lidar_only.json` from the massing pass lists them.
- The worst roof cells are all explained in NOTES:
  - the Assembly Room NE corner, 15.1 against 16.3–17.2;
  - the strip by McCormick;
  - the cornice crown inside the 0.6 m parapet ring.
- None is structural.

The NOTES "Lidar check" table still quotes the massing-pass numbers (0.9304, 308 cells). Its facade-pass section has the
current 0.9374 / 278. The waiver text gives no total, so nothing there needs to change.

## Prioritized defects

### HIGH

**1. Window glass lies 2 cm in front of solid, uncut massing walls, so every window z-fights at the distances the slab is seen from.**
- **Where:** every `pair()`, `single()`, `slot()`, `arch_pair()`, `gf_window()`, `door()`, `storefront()` and `grille()` pane.
  They all call `W.mb.rect_w(a, b, za, zh, G_W, 1, GLASS…)` with `G_W = 0.02` (`src/facades.py` line 50). The faces behind them are
  massing faces that are never cut.
- **Evidence:**
  - `audit.txt`: 510 glass faces sit 0.020 m and 11 sit 0.005 m in front of an opaque face, 1,626 m² in all.
  - Area by the wall behind:

    | Glass | Wall behind | Area |
    |---|---|---|
    | `MAT_GlassDark` | `M_Slab` | 1,228 m² |
    | `MAT_GlassShopfront` | `M_NEWing` | 99 m² |
    | `MAT_GlassDark` | `M_LowSW` | 79 m² |
    | `MAT_GlassDark` | `M_PorchSE` | 62 m² |
    | both | NE terraces, north strip and Assembly Room | the rest |

  - The largest panes:
    - the Forbes entrance glazing `F_PorchSE_SE0`, 33 m² at (u 12.9, v −25.7);
    - the five NE wing storefront bays, 13 m² each, on u 39.2.
  - The runtime camera is near 0.1 / far 4000 with a standard 24-bit depth buffer (`src/main.ts:153`). The depth step is
    d² / (0.1 · 2²⁴), which is 0.013 m at 150 m and 0.024 m at 200 m. So the 2 cm gap is lost from about 180 m.
  - The 45 m slab is the tallest thing on the Bigelow / Fifth corner. It is seen from Schenley Plaza, the Cathedral lawn and Forbes
    at 150–400 m, and the hero LOD shell reuses this geometry.
  - This is the same defect as St Paul Cathedral defect 1 (3.1 cm) and Cathedral of Learning defect 1.
- **Fix:** never lay a pane over an uncut face. Either option is neutral for the lidar check, the shadow and the collider.
  - Preferred, as done for St Paul: knife each opening's rectangle (and the arch outline for `arch_pair`) into the massing wall face
    it sits on, and give the inner face the glass material. The massing stays closed, and the skin's reveal (now `G_W`..`OFF`) runs
    from 0 to `OFF`.
  - Cheaper: move the glass to `G_W ≥ 0.10` and the skin to `OFF ≥ 0.20`, keeping the 0.10 reveal. Shift the sash, mullion and
    door detail by the same 0.08. The gap then holds out to about 410 m. This moves the skin 0.08 m outward, so re-run verify.
  - Re-run the `audit.py` glass section: no glass face should have an opaque face within 0.10 m behind it.

### MEDIUM

**2. The court skylight's west ribs lie in the glass plane, so they z-fight at any distance.**
- **Where:** `R_CourtSkylightRibs` (`ROOF_DETAIL`), the 16 rib faces on the west slope of `M_CourtSkylight`.
  - Location: u −2.0 (−4.1 at the north hip), v −0.25..16.25, z 15.8–16.3; world about (−795.8, −176.8).
  - Plane: normal (−0.196, −0.187, 0.963), d = 204.81 for both the ribs and the glass (`probe_cop.py`).
- **Evidence:**
  - `audit.txt` coplanar scan: `M_CourtSkylight[MAT_SkylightGlass] x R_CourtSkylightRibs[MAT_MetalPanel]`, 3.3 m² overlapping.
  - The other slopes' ribs stand 0.06 m off their glass.
  - The `nrm * 0.06` offset in `ribs()` (facades.py around line 1066) uses `p.normal`. On this facet of the hip with per-corner
    eaves, that normal does not move the rib off the plane, or the face is non-planar and its rib is built on the neighbouring
    triangle.
  - It shows in `court.png`. The slope is seen from the slab windows and from every oblique.
- **Fix:**
  - Build each rib from the triangle it lies on, and offset it by that triangle's world normal (`matrix_world.to_3x3() @ normal`).
  - Or check every rib vertex for a distance of 0.04 m or more from the glass with a BVH `find_nearest`, and push it out if not.
  - Re-run the coplanar scan. It should show no glass × metal pair.

**3. The quad-side (SW) elevations are blank brick walls.**
- **Where:**

  | Face | Location | Tris | Openings |
  |---|---|---|---|
  | `F_AssemblyRoom_SW3`, `F_AssemblyRoom_SW5` | u −29.2 / −26.0, z 8.7–15.1 | 16 each | none |
  | `F_NorthStrip_SW3`, `F_NorthStrip_SW5` | | 16 each | none |
  | `F_LowSW_SW3` | u −42.0, v −14.3..2.6 | 46 | the assumed door only |

- **Evidence:**
  - `west_door.png` and `quad.png` show plain brick from grade to coping across the Schenley Quad side.
  - The cause: `low_face()` places windows only where `W.fits(…, *ROW_GF)` holds. `ROW_GF` starts at 8.10, but the quad grade is
    8.9–9.1, so every window fails the `below=0.3` test.
  - The hotel's dining-room and kitchen blocks have windows on the quad side. The SW face is a public elevation: the quad, and the
    path to Litchfield Towers.
- **Fix:**
  - On faces where `W.ground(c) > ROW_GF[0] - 0.3`, place the main-floor windows relative to local grade: sill at
    max(ROW_GF[0], ground + 0.9), head ROW_GF[1], with a 2.5 m minimum height.
  - Or give these faces a row of high clerestory windows at 10.0–11.9.
  - Keep the same 3.6 m rhythm and the stone water table.
  - If the openings were not seen, record them in NOTES "Uncertainties".

**4. Above the portico, the 2nd floor and its string course differ from Street View.**
- **Where:** `F_Slab_NW6` (and probably the SE and NE faces), z 12.85–16.5.
- **Evidence:** Street View, Fifth Ave, Oct 2024, at 25° fov:
  - The row directly above the portico entablature has plain dark double-hungs set in brick, with no cream stone surround.
  - The stone string course runs *above* that row, under the 3rd-floor sills, at about 16.3–16.5.
  - In the model, the 2nd floor has full stone surrounds and the belt `BELT_GF` sits at 12.85–13.25, level with the portico top.
- **Fix:**
  - For `k == 0` in the floors loop, call `pair(..., sur=False)` (keep the stone mullion and a plain sill).
  - Move the main stone belt to about 16.35–16.65 (FLOORS[1] − 0.3 .. FLOORS[1]), and keep a thin 0.15 m band at the portico top
    if wanted.
  - Check the NE face from the Bigelow pano: the row above the wing is framed there, so this may apply to the NW and SE faces only.

**5. The assumed west (quad) door half faces a 1.4 m slot behind `M_ServiceCourtSW`.**
- **Where:**
  - The door on `F_LowSW_SW3` is centred at v −0.5 on u −42.0 (world −820.1, −209.3), 2.0 m wide with a 2.8 m stone head
    (v −1.9..0.9).
  - `M_ServiceCourtSW` covers u −51.6..−43.4, v −11.0..−0.6, to 12.2.
- **Evidence:**
  - `audit.txt`: the walk on v −0.5 is blocked at u −51.7 by the service-court block.
  - The walk on v 0.3 reaches the door at 8.97 (max riser 0.04).
  - In `west_door.png`, the right half of the door and its head are hidden behind the block's corner.
- **Fix:** the door position is an assumption (NOTES). Move it clear of the block, to v ≈ 1.4 (the 1.2 m half-width plus margin
  stays inside the face end at 2.6). Or move it to the low block's NW face (`F_LowSW_NW2`, v 2.6), which faces the open quad path.
  Update the NOTES Entrances table.

### LOW

**6. Red-brick flat arches and keystones on the limestone SE projection.**
- `gf_window()` always adds a BRICK soldier course over each window. On `F_PorchSE_SE0` / `_NE1` / `_SW3` (all limestone) this puts six
  red slabs across the Forbes front (`forbes_ent.png`, `forbes.png`).
- Fix: pass the material in (STONE on `porchse` faces), or skip the flat arch there.

**7. `M_ServiceCourtSW` is a blank brick box of uncertain ownership.**
- Location: u −51.6..−43.4, v −11..−0.6, 12.2; 3.3 m above the quad grade.
- It is lidar-only (in no OSM outline), and NOTES says it may belong to Bruce Hall.
- As modelled, it is a windowless brick cube in front of the west door (`west_door.png`).
- Fix: give it the low block's coping and a service door or louvres. Or, if the integrate step finds that Bruce Hall's procedural
  mass already covers it, drop it and record the decision in NOTES.

**8. Colliding handrail posts on the door axes.**
- Location: `P_PorticoRails` at u 6.13 / 16.27 (v 36.95–37.95), and `P_PorchNERails`' centre rail at v 5.70 (posts at u 45.68).
- These stand out from the steps, so `kit/proxies` keeps them in the collider even though they are `cm_collide = 0` detail.
- Effect: a straight walk along a side-door axis or the Bigelow centre line stops at the first riser (`audit.txt`: "blocked at
  +0.36"). The main centre door (u 11.2) and off-axis walks (u 4.8, v 3.0) are fine.
- Street View (Fifth) shows the portico handrails near the inner column lines rather than centred on the side doors.
- Fix:
  - Move the portico rails to about u 8.2 / 14.2, just inside the inner columns.
  - Move the Bigelow centre rail 0.6 m off the axis, or drop it if the Bigelow pano does not show it.
  - Use any rail-free line for the manifest walk viewpoints.

**9. Cross-material coplanar slivers at the threshold of every main door.**
- The hole sills of the three portico doors are BRICK up-faces at 7.15 lying in the plane of the limestone `M_PorchNWDeck` top
  (0.2 m² each, at u 6.13 / 11.20 / 16.27, v 32.22).
- The NE wing centre bay sill (`F_NEWing_NE1`, 0.41 m² at u 39.27, v 5.7, z 6.50) does the same with `M_PorchNEDeck`.
- These are visible at the doors as flicker.
- Fix: don't emit the sill `rect_z` where the hole bottom equals the deck or landing top, or lift door holes to start 0.01 m
  above the deck (a threshold strip).

**10. Skin overlaps at three slab corners.**
- The skin's corner extension makes cross-material coplanar overlaps:
  - `F_Slab_SE0` × `F_TerraceS_SE0`: 2.0 m² in a 0.2 m strip at u 24.22..24.42, v −20.84, z up to 10.3. It is brick vs
    limestone, because `M_TerraceS` starts at u 24.22, inside the slab's SE face line.
  - Smaller same-plane overlaps at the slab/low-block corner (u −1.1, v −20.8) and the slab/north-strip corner (u −1.1, v 32.3).
- Fix: start `TERR_S` at u 24.42 (the slab face), or clip the terrace skin where the slab skin already covers it.

**11. 11 materials give 11 draw primitives after pack.**
- That is over the 8-draw runtime target in the hero budgets.
- `MAT_GlassShopfront` (0.10, 0.13, 0.15) is almost the same as `MAT_GlassDark` (0.09, 0.11, 0.13).
- `MAT_WhitePanel` (sashes) and `MAT_DarkBronze` are small. `MAT_PaintedMasonry` (penthouses) could share `MAT_Limestone`.
- Several other heroes also run 9–13, so this is low. If the integrate step enforces draws, merging the two glasses and the
  penthouse paint gives 9.

**12. The collider has little headroom: 15,254 / 16,000.**
- Fixes 2–6 must put new parts in `*_DETAIL` or `cm_collide = 0` unless they have to collide (the moved door does).
- Re-run `hero.mjs stats` after each fix.

**13. Known uncertainties (keep, as NOTES records them).**
- The Forbes entrance glazing and canopy are assumed: the SE face was hidden in the panoramas.
- The 6.7 SE terrace has no stair or ramp. Real access is unknown; it is in the landscape hand-off.
- The NE terraces are modelled as glazed one-storey blocks; Street View shows only brick there.

## Entrances (collider walk check, `audit.txt`)

| Door | Sill | Walk result |
|---|---|---|
| Main portico, centre door (u 11.20, v 32.15) | 7.15 | Plaza 6.48–6.63 → 0.06 / 0.15 / 0.15 / 0.15 → deck 7.15, flat to the door. Max riser 0.15. |
| Portico side doors (u 6.13 / 16.27) | 7.15 | On the axis: blocked at the first riser (v 37.94) by the handrail post (defect 8). At u 4.8: same risers to 7.15, then the wall. Off-axis is reachable. |
| Portico from the sides (v 34.5) | — | The cheek blocks at u 2.6 / 19.8 stop it. That is correct: the steps run across the front only. |
| Bigelow / Lower Lounge (centre bay v 5.7, u 39.2) | 6.50 | v 3.0: plaza 5.30–5.48 → 0.07 + 6 × 0.15 → deck 6.50 → stops at the glazed bay. On the centre line, blocked at the foot by the centre handrail post (defect 8). Off the steps (v 12), the 0.9 m deck edge stops it, as intended. |
| Forbes (u 12.95, v −25.68) | 3.22 | At grade: Forbes walk 4.2 → 3.1 → 3.19, no riser, stops at the glazing. The canopy is at 6.8–7.1. |
| West / quad (v −0.5, u −42.0) | 8.98 | v 0.3: flat quad 8.92–8.97, max 0.04, reaches the door. v −0.5: blocked by `M_ServiceCourtSW` (defect 5). |
| SE raised terrace (6.7) | — | No way up: the grade at its foot is 3.3–4.6. A NOTES uncertainty and landscape hand-off. |

## Registration note

- OSM way/154245869 (the outline) and the building:part way/1039983177 (the slab) are both replaced by the hero.
- Check that `public/data/buildings.json` nests the part under the outline. If it doesn't, list `way/1039983177` in `--hide`.
- The neighbours (Bruce Hall, McCormick Hall, the link way/535897008) stay procedural.
- Manifest: `"cmu": false`.

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted in `src/facades.py`, which re-runs `massing.py` in memory, knifes the panes, verifies and saves.
`massing.py` is unchanged. The pre-fix scripts are kept as `src/*_preexport.py.bak`. The check scripts and renders are in
`renders/fixes/`: `audit.py` is the reviewer's audit plus walks to the moved west door and the new service door, and
its output is `audit_after.txt`. The WORKBENCH renders came from the reviewer's `multi.py` and held the
`william_pitt_union` render lock, which was released afterwards.

| # | Defect | Fix | Check |
|---|---|---|---|
| 1 | Glass 2 cm over uncut walls | `G_W = 0`, and every pane goes through `pane()`. At the end, `knife_panes()` cuts each pane into the massing face it lies on: the face is re-tessellated around its holes and each hole becomes a pane face with the pane's material. That is 529 panes in 35 faces, with 0 loose and 0 overlaps. The skin reveal now runs from 0 to `OFF`. The arched 7th-floor panes are knifed as arch outlines. The oculi are no longer a disc 5 mm over the skin: each is a square skin hole filled back to the circle, with a round reveal and a round knifed pane. Sills, door heads and the Forbes canopy now start at the skin plane, so they no longer overlap the reveal faces by 1 cm. | `audit_after.txt`: 0 glass faces with an opaque face 0.005-0.10 m behind them (was 521 faces, 1,626 m²). 604 glass faces, 2,687 m². All 33 massing volumes are closed and have positive volume. The see-through probe has 0 back-face first hits. |
| 2 | Court skylight ribs in the glass plane | `ribs()` splits each rib into 4 segments and puts every vertex 0.07 m off the nearest glass triangle (a BVH over the triangulated glass), not off the polygon's mean normal | The coplanar scan no longer lists any skylight glass × metal pair |
| 3 | Blank quad-side walls | `low_face()`: where the grade is above `ROW_GF[0] - 0.3`, the sill is at max(8.10, grade + 0.9). The head is max(11.90, sill + 2.5), capped 0.95 m under the coping, with a 1.8 m minimum. Windows keep the 3.6 m rhythm. | `F_LowSW_SW3` now has 4 openings (door + 3 windows), `F_AssemblyRoom_SW3/SW5` 2 each and `F_NorthStrip_SW3/SW5` 1 each (`quad.png`, `west_door.png`). Recorded as assumed in NOTES. |
| 4 | 2nd floor / string course above the portico | NW and SE faces: the floor-2 pairs have no surround and get a plain stone sill. The main string course moves to 16.36-16.66 (`BELT_2`), with a thin band at the portico top at 12.95-13.15. The NE and SW faces keep `BELT_GF`. Belts that stop at a corner where the neighbouring face has no matching band now stop square, with closed ends (`wrap=False`). | `fifth.png` |
| 5 | West door half hidden | Moved to v 1.2 (opening v 0.2-2.2, head v 0.0-2.4), clear of `M_ServiceCourtSW`, which ends at v -0.6 | Walk on v 1.2 from the quad reaches the door at 8.97 with no riser (`audit_after.txt`). NOTES Entrances updated. |
| 6 | Red arches on the limestone SE projection | `gf_window(..., arch=STONE)` on the porch-SE faces | `forbes_ent.png` |
| 7 | Blank service-court box | Kept: it is in no OSM outline, so no procedural building fills it. A steel service door (1.2 × 2.4 m, stone head) on its NW (quad) face at u -46.0, and steel louvres high on the NW and SW faces. The coping was already there. Recorded as assumed in NOTES. | Walk on u -46.0 reaches the door at grade (`audit_after.txt`), `quad.png` |
| 8 | Rail posts on door axes | Portico handrails moved to u 8.20 / 14.20 by the inner columns. The NE centre handrail is dropped. The NE canopy posts also sat on the centre line (v 5.72, every 3.89 m from -5.95), so the walk up the Bigelow steps stopped at a post on the deck edge. They now stand on the wing's pier lines (v -5.95 / -2.19 / 3.07 / 8.33 / 13.59 / 17.40), and two of them flank the centre door. | All three portico door axes climb 0.05/0.15/0.15/0.15 to 7.15 and reach the doors. The Bigelow centre line v 5.7 climbs six 0.15 risers to 6.50 and reaches the door (`porch_ne.png`). |
| 9 | Door sills flush with the deck tops | `build_skin()` builds no sill face where an opening starts on the band bottom (a deck) | The coplanar scan no longer lists `F_Slab_NW6 × M_PorchNWDeck` or `F_NEWing_NE1 × M_PorchNEDeck` |
| 10 | Skins overlapping at collinear corners | `trim_collinear()`: where two volumes' walls are coplanar, the lower-priority skin stops where the higher one ends (slab > SE projection > wing > low > terraces > others); 5 ends trimmed | The slab × terrace, slab × low block and slab × north strip skin pairs are gone from the coplanar scan. What remains are interior massing contacts (`M_CourtRoof × M_CourtSouth` and others, hidden inside the volumes) and same-material stone cap slivers under 0.7 m², all already in the review's list. |
| 11 | 11 materials / 11 draws | `MAT_GlassShopfront` → `MAT_GlassDark` and `MAT_PaintedMasonry` → `MAT_Limestone` (the colours were nearly the same) | 9 materials. The pack gives 9 primitives in 8 meshes. |
| 12 | Collider headroom | New parts are detail (louvre blades, push bar, ribs, rails) or skin reveals. The knifed panes dissolve back into the walls in the proxies. | Collider 15,299 / 16,000, decimated in the upper zone, not collapsed. Shadow 612 / 3,000. |

Verify after the fixes (`hero.mjs verify --accept-iou`, same waiver): roof median 0.07 m, p95 0.37 m, bias -0.04,
tolerant IoU 0.9374, 278 lidar-only cells and 0 model-only cells, model max 52.55 against DSM 53.01. `targets_missed`
lists only the IoU, which is waived. Model: 36,624 triangles (+4.9k from the knife's re-tessellation and the new
windows), 142 objects. Pack: `public/models/william_pitt_union.glb`, 942.3 kB, 9 primitives, `"ok": true`,
and glass ids give 35 open and 1,106 punched triangles.
