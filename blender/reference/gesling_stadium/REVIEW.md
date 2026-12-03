# Gesling Stadium: independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model only and changed nothing in it. The .blend was never saved: every
probe and render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts: `renders/review/audit.py`
(object bounds in frame G, bottoms vs DEM, massing closure, unsupported bottoms, coplanar scan, overlaps; output in
`renders/review/audit.txt`) and `renders/review/multi.py` (renders). Lidar probes were plain Python over
`ref_site.json` points (not kept). Every render and the Chrome session held a `render-lock.mjs` slot (owner
`gesling_stadium`).

Frame G as in NOTES.md: origin (411.95, -131.83), -16.216 deg; `x = 411.95 + 0.96021 u + 0.27929 v`,
`y = -131.83 - 0.27929 u + 0.96021 v`. u runs along the stands (ESE), v = 0 is the shared garage edge, v < 0 toward
the field. Model: `GESLING_STADIUM` in `blender/gesling_stadium.blend` (46 mesh objects, 14,168 tris, 12 materials,
2 signs), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify gesling_stadium --ref blender/reference/gesling_stadium/ref_masked.json` and `hero.mjs stats
  gesling_stadium` (both re-run; identical to the facade pass).
- `renders/review/audit.py` (see above).
- Raw lidar probes in frame G: south-side structures (DSM - DEM and points by v band), the press-box flanks
  (returns per 0.5 m cell split by height), the aisles (rake residual across each vomitory line) and the seating row
  pitch (periodicity of the rake residual along v, per section, with the garage deck as a control).
- WORKBENCH renders in `renders/review/`: `top_site`, `top_stand`, 8 obliques `obl000`..`obl315` around the stands
  (85 m out, 70 m up; the number is the world heading the camera looks toward), `site020` / `site200`, and eye level
  `e_field_stands`, `e_pressbox`, `e_sv2015_h45` / `_h315`, `e_west_end`, `e_east_end`, `e_top_aisle`,
  `e_rows_close`, `e_garage_deck`, `e_scoreboard`, `e_scoreboard_far`, `e_south_masts`, `e_goal_w`.
- Google Maps, viewed only, nothing saved or traced:
  - Google 3D (Dec 2026 session): stands from the field at heading 16, from ~75 m and ~35 m up (the close one resolves
    the press box, its flanking pylons, aisles, vomitories and bank stairs); the south side from the stands (heading
    187: West Wing / Resnik, the campus gateway, the south sideline); the scoreboard from the west (lands at the
    intramural field, back of the scoreboard visible).
  - Street View Jun 2013 pano on the south track edge at (40.4427833, -79.9404184) ≈ local (430.8, -245.8),
    headings 20, 100, 200: the whole grandstand across the field, the east scoreboard, and the campus gateway
    (brick piers, green gate) in the foreground with the West Wing / Resnik passage behind.

## Scorecard (1-5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Masked verify: tolerant IoU 0.9734, roof median 0.17 / p95 0.32, 0 model-only cells, model max 38.0 vs DSM 37.59 (mast heads). Rake, back wall, press-box roof, 8 mast heads, scoreboard and goal crossbars are all lidar-fit. Stand length 99.9 m and the 5 sections / 4 aisle lines match Google 3D. |
| Massing | 3 | Bowl, back wall, deck strip, press box and masts are right. The two press-box flanks are modelled as open canopies on thin posts; Google 3D and the lidar show solid tan pylons (defect 1). |
| Seating bowl (field face) | 3 | Vomitories with dark portals at all 4 aisle lines, front cross-aisle and wall, grass bank and pipe rails all match. But the terraces have 12 rows of 0.80 m where the lidar shows a 0.61 m pitch (~16 rows, defect 2), and 2 of the 6 bank stairs do not exist (defect 3). |
| Press box | 3 | Two glazed bands with white frames, the "GESLING STADIUM" name band, grey low gable roof and the flagpole match. Flanking pylons wrong (1), back face is glass toward the garage deck (4), 7 lites per band where Google 3D shows 8 (7). |
| Back wall / garage edge | 4 | Tan precast with pilasters ~3 m apart and a cap, masts standing in it, deck strip at the lidar deck heights so the garage hero can butt on at v = 0. The garage-side face of the parapet is grey concrete (8) and MastN4's pole floats over the deck ramp (9). |
| Masts, scoreboard, goals | 4 | 8 masts at the lidar head positions and heights, 4 x 3 lamp grids, catwalks; no stands on the south side is correct (lidar: nothing above 0.5 m between the track and the south bank except the temporary stage at u 38-70, v -74..-98 and the goal post; Google 3D h187 shows grass bank + a tent). Scoreboard maroon with "Carnegie Mellon" header, maroon back (Google 3D). Goal posts white goosenecks at the lidar crossbars. |
| Site completeness | 2 | The campus gateway between West Wing and Resnik (brick piers, gate, stairs) is not modelled (defect 5). Fence, field, track and markings are deferred to a landscape spec that does not exist yet (defect 6). |
| Ground contact | 5 | No sunk or floating objects: stand base 0.9-1.6 m under the DEM, doors 0.02-0.12 m into grade, bank stairs follow the DEM, goal and scoreboard posts 0.3-0.5 m into grade, south mast poles 0.5-1.0 m in. |
| Model quality (web) | 4 | 14,168 / 60k tris; SHADOW 1,456 / 3,000; COLLIDER 12,740 / 16,000; 12 materials (pack regroups to <= 8 meshes); glass naming ok (`MAT_PressBoxGlass`); all 33 massing volumes closed and positive; detail collections `cm_collide = 0`; `SIGN_1` / `SIGN_2` carry `text`. Only hidden or same-material coplanar faces (defect 12). |

## Lidar metrics

`hero.mjs verify gesling_stadium --ref .../ref_masked.json` (re-run 2026-12-02, unchanged from the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.170 m | <= 0.15 target missed (gate 0.3 ok) |
| roof_residual_p95_abs | 0.321 m | <= 1.0 ok |
| roof_bias_median | -0.17 m | |
| iou_lidar_tolerant | 0.9734 | >= 0.97 ok |
| iou_lidar (raw) / iou_osm | 0.8947 / 0.7793 | |
| cells lidar-only > 1 m | 29 | garage W stair tower (405-408, -136) and garage E stair tower + trees (508-511, -165..-175), all outside this hero |
| cells model-only > 1 m | 0 | ok |

The missed median target is explained: 35 of the 45 compared cells are the 0.4-slope press-box roof (max-DSM cell
sampling sits up to 0.28 m above the cell centre; the raw-point residual is 0.06), and the rake cells read low
because the verify ray lands on a tread where the 1 m max-DSM keeps the bench tops. Fixing the row pitch (defect 2)
should help the rake cells a little. The masked reference (`ref_masked.json`, garage outline set to DEM) is fair:
without it every one of the 603 extra lidar-only cells is garage deck or stair tower.

## Prioritized defects

### HIGH

**1. The press-box flanks are solid tan pylons, not open canopies on posts.**
- **Where:** `M_PressBox_WingW` / `M_PressBox_WingE` (`GESLING_STADIUM_MASSING`, u 41.0-44.5 / 56.0-59.0,
  v -5.0..-0.6, z 30.8-31.1, `MAT_MetalRoof`); the canopy posts in `F_PressBox_skin` at G(41.6, -4.75) = world
  (450.6, -148.0) and G(58.6, -4.75) = (466.9, -152.8); the canopy fascias in `F_PressBox_detail`; the benches in
  `F_Seats_detail` that run under the canopies (rows behind v -5.0 at u 41.0-44.45 and 56.05-59.0). Renders:
  `e_pressbox.png`, `e_field_stands.png`, `e_top_aisle.png`.
- **Evidence:**
  - Google 3D close oblique from the field (heading 16, ~35 m up): a tall tan pylon on each side of the press box,
    rising from the top seat rows (the press box's base line) to roof level, about a quarter of the glazed width wide,
    with a cap that flares outward at the top and a dark top. No open bay, no thin posts, no seats under it.
  - Lidar (returns per 0.5 m cell): over u 42.5-44.5 and 56.0-58.0, v -4.5..-1.5 there are only roof returns
    (29-31 m) and **zero** seat-level returns; over u 41.0-42.0 and 58.0-59.0 roof and seat returns mix (the cap
    overhangs open seats); at v -5.0 the cells hold a full vertical spread (the pylon front face).
- **Fix** (`massing.py` + `facades.py`):
  - Add `M_PressBox_PylonW` = `rect(G, 42.3, 44.5, -5.0, -0.6)` and `M_PressBox_PylonE` = `rect(G, 56.0, 58.2, -5.0,
    -0.6)`, base 21.0, top 30.8, `MAT_PrecastTan` (massing, so the shadow proxy and collider get them).
  - Keep the cap slabs at u 41.0-44.5 / 56.0-59.0 (the lidar roof) but make them `MAT_PrecastTan` with a 0.4 m tan
    fascia all round (the flared cap), optionally a dark top face.
  - Remove the two canopy posts and the canopy fascias. Stop the benches at the pylons (gap u 42.25-58.25 for rows
    whose bench lies behind v -5.05); the seats at u 41.0-42.3 / 58.2-59.0 stay, under the cap overhang.
  - Optional detail: a shallow vertical recess (0.1 m) up the field face of each pylon, as in the 3D mesh.
  - Re-run verify (masked); the roof cells there are unchanged.

### MEDIUM

**2. The terraces have 12 rows of 0.80 m; the lidar shows a 0.61 m row pitch (~16 rows).**
- **Where:** `ROW_V` / `ROW_Z` / `N_ROWS` in `massing.py` (all `M_Stand_*` profiles), and everything built from them
  in `facades.py`: `F_Seats_detail`, `F_Aisles_Vomitories`, the aisle handrails in `F_Rails_detail`. Render:
  `e_rows_close.png`.
- **Evidence:** the rake residual `z - (24.15 + 0.498 v)` over v -11.9..-2.3, binned at 0.05 m, has one strong
  periodic component at **0.6125 m** (Fourier amplitude 2.3-2.7 in every one of the 4 sections, against <= 0.6 for
  every period from 0.5 to 2.4 m, including 0.80 m at 0.3-0.5). The 1.225 m component is weak and the profile folded
  at 1.225 m shows two identical cycles, so 0.61 m is the fundamental, not half of a 1.2 m tread. Control: the
  garage deck point density has no 0.6 m periodicity, so it is not a scan pattern. Bench lines (residual peaks) at
  v ≈ -10.3, -9.72, -9.12, -8.5. Published capacity (3,500-3,900) also needs ~16 rows: 12 rows x ~88 m of bench is
  ~2,300 seats at 0.46 m each, 16 rows ~3,050.
- **Fix:** `N_ROWS = 16` (ROW_D = 9.65 / 16 = 0.603 m, riser 0.30 m on the 0.498 rake; nosings then sit at -11.9,
  -11.30, -10.69, -10.09, -9.49, ... and the bench tops land within ~0.08 m of the lidar bench lines).
  `VOM_ROW = 4` (row 4's nosing is v -9.49, the same portal face as now). Bench `BENCH_D` 0.30 -> 0.25 and the bench
  back edge 0.12 m in front of the next riser; brackets as now. Seats grow to ~7,600 tris (budget fine). Re-run
  verify.

**3. Two of the six bank stairs do not exist.**
- **Where:** `F_Front_Wall_BankStairs` stairs at u 21.25 (foot ≈ world (427.8, -153.4)) and u 79.6 (≈ (483.8,
  -169.7)), their side rails in `F_Rails_detail`, and the matching gaps in the front wall + rail.
- **Evidence:** Google 3D from the field at two altitudes: stairs down the grass bank only at both ends of the stands
  and at the two centre aisle lines (u 40.75, 60.0); the bank is unbroken grass in front of the outer vomitories.
  Street View Jun 2013 (heading 20) shows the same 4 stairs.
- **Fix:** `STAIRS_U = [2.2, VOM_C[1], VOM_C[2], U1 - 2.2]` in `facades.py`; the front wall and rail then run
  continuous across u 21.25 and 79.6.

**4. The press box's back face is glass, facing the garage top deck.**
- **Where:** `M_PressBox_Body` face at v -0.6, u 44.5-56.0, from the deck (27.6 west of u 55; 24.5 at u 55-56) /
  parapet coping (28.05) up to 30.6, `MAT_PressBoxGlass`. Render: `e_garage_deck.png` (a full-width dark glass wall
  above the parapet). Night lighting picks glazing by material name, so it would glow toward the garage too.
- **Evidence:** the facade pass skinned the front and the sides only; nothing covers the back. The back is not
  visible in the 2013 pano or legible in Google 3D, so the glass there is a leftover of the massing material, not an
  observation.
- **Fix:** give that face `MAT_PrecastTan` in `massing.py` (or a tan skin at v -0.6..-0.56 from 27.55 to 30.6 in
  `facades.py`) with one steel door (`MAT_MetalPanelDark`, 1.0 x 2.2 m) at deck level near u 50, the press box's
  access from the garage roof. Keep the glass on the field face only.

**5. The entrance from campus (gateway between West Wing and Resnik) is not modelled.**
- **Where:** south edge of the track, at the foot of the passage between West Wing and Resnik House, approx. world
  (430-436, -241..-245) (Street View Jun 2013 pano at ≈ (430.8, -245.8), looking heading 20: the piers are 2-3 m in
  front of the camera). Nothing in this hero, West Wing or Resnik covers it.
- **Evidence:** Street View Jun 2013: two square tan-brick piers (~1.3 m wide, ~1.5 m tall) with cast-stone caps, a
  green steel gate between them, a maroon plaque on the right pier, galvanised pipe rails. Google 3D heading 187: a
  stepped gateway with two flights of stairs flanking a central pier block, coming down from the West Wing / Resnik
  passage to the track.
- **Fix:** add a `GESLING_STADIUM_GATE` collection: 2 brick piers (`MAT_Brick` / the West Wing tan brick material
  name if it already exists) with `MAT_CastStone` caps, the gate as a thin `MAT_SteelGreen` panel with
  `cm_collide = 0` bars, the plaque as `SIGN_3` with text `(plaque)` (illegible, not drawn), and the two short stair
  flights + rails if the landscape spec does not take them. Measure the pier positions from the DEM / DSM first.

**6. Field, track, markings and the track fence have no landscape spec (coordination, outside this lane).**
- **Where:** `data/landscape/` has no file covering way/220799873; `build_ground.py` paints the pitch, the track
  relation/11940538 and the steeplechase as generic OSM `pitch`. The NOTES decision to keep these out of the hero is
  right.
- **Evidence (Google 3D):** green turf; cardinal-red end zones with white "CARNEGIE MELLON"; yard lines, numbers, hash
  marks; the Tartan shield at midfield; white team boxes on both sidelines; red 8-lane track with white lane lines;
  teal apron in the west D; jumps and the steeplechase pit in the east D; chain-link fence along the outer track edge
  in front of the stands.
- **Fix:** a follow-up `landscape-area` run for a `gesling_stadium` area (track surface with lane-line `repeat`,
  turf and markings as in `west_tcs_field.json`, `chainlink_fence` line along the track edge below the bank stairs,
  keeping gaps at the 4 stairs). Not for the export lane.

### LOW

**7. Press box: 8 lites per glazed band, not 7.**
- **Where:** `F_PressBox_detail` mullions (`for j in range(8)`, spacing `(G1 - G0) / 7`), both bands.
- **Evidence:** Google 3D close oblique: 7 intermediate mullions per band (8 lites), the same in both bands.
- **Fix:** `range(9)` with `/ 8`. The base below the lower band reads light cream in Google 3D; `MAT_WhiteMetal` for
  the base panel is optional.

**8. The garage-side face of the parapet is grey concrete.**
- **Where:** the `M_Stand_*` faces at v -0.6 above the deck strip (deck 27.6 / ramp 24.5-27.4 up to 28.05), u 0-99.9.
  Visible from the garage roof (`e_garage_deck.png`, `obl180.png`). The NOTES say the parapet is modelled here, so the
  garage hero will not cover it.
- **Fix:** a 0.04 m `MAT_PrecastTan` skin on v -0.6..-0.56 from the deck height to 27.83 in `F_BackWall_precast`.

**9. MastN4's pole base floats 0.37 m over the deck ramp.**
- **Where:** `M_MastN4_Pole`, base 27.75 at G(97.08, -0.58); the part over `M_DeckStrip_E` (top 27.38 there) is open
  underneath. N1 has 0.15 m over `M_DeckStrip_W`.
- **Fix:** base the N poles at 27.2 (they are embedded in the wall anyway).

**10. Scoreboard: light sponsor strip under the maroon frame (unverified for today).**
- **Where:** `F_Scoreboard_skin` bottom strip (z 20.70-21.50), `M_Scoreboard`.
- **Evidence:** Street View Jun 2013 shows a light/blue band below the maroon cabinet. Google 3D shows only the
  maroon back. Change only if newer imagery confirms it.

**11. Aisle stairs above the vomitories: possibly two flanking aisles to the top, not one centre aisle.**
- **Where:** `F_Aisles_Vomitories` rows >= `VOM_ROW` (one 1.5 m aisle at each vomitory line with a centre handrail).
- **Evidence:** in the close Google 3D view, the light aisle strips on both sides of each portal seem to continue to
  the top cross-aisle with bench rows between them above the portal. The lidar is inconclusive: the residual is only
  ~0.08 m lower at the vomitory line than beside it (a real aisle should read 0.2+ m lower).
- **Fix:** check with a closer Street View or 3D view before changing anything. If confirmed, extend the two flanking
  aisles (1.1 m) to the top row and run benches across above the portal.

**12. Coplanar strips (same material, not visible).**
- `F_Front_Wall_BankStairs` front face shares v -13.33 with the `M_Stand_*` front faces over z 17.5-17.6 (both
  `MAT_Concrete`); the front wall's end faces share u 0 / 99.9 with the stand end caps. Start the front wall at
  z 17.6 to remove them. Every other coplanar pair is inside a volume or face-to-face (`audit.txt`).

## Notes for the export / integrate lanes

- Run verify with `--ref blender/reference/gesling_stadium/ref_masked.json`; plain `ref.json` fails on garage cells only.
- The 3.1 m step at u 55 between `M_DeckStrip_W` (27.6) and `M_DeckStrip_E` (24.5) is the real garage deck ramp
  (lidar), not a defect; the East Campus Garage hero must start at v = 0 with the same heights.
- The south masts stand in the tree belt on the bank (v -102..-103): expect `tree_hero_clash.py --hero
  gesling_stadium` findings there.
- After defect 1 the `F_PressBox_skin` tan side panels on the box (u 44.45-44.5 / 56.0-56.05) are inside the pylons and
  can go.

## Fixes after review (export pass, 2026-12-02)

All fixes are scripted in `src/massing.py` / `src/facades.py` (re-run `facades.py`, which re-execs the massing). Check
renders (WORKBENCH, under the render lock) are in `renders/export/` (`renders/export/multi.py` = the review's
`multi.py` plus three gateway views).

| # | Sev | Fix |
|---|---|---|
| 1 | high | `M_PressBox_PylonW/E` (u 42.3-44.5 / 56.0-58.2, v -5.0..-0.6, 21.0-30.7, `MAT_PrecastTan`) added; `M_PressBox_WingW/E` are now tan caps 30.7-31.1 (0.4 m fascia) over the lidar roof extents. Canopy posts and fascias removed. Benches stop at the pylons (gap u 42.25-58.25 for rows whose back edge is behind v -5.05); the press-box gap now also catches the row whose bench would run into the press-box skin. Back-wall pilasters skip u 42.3-58.2. The flagpole now stands on the W cap overhang (31.05-37.17). |
| 2 | medium | `N_ROWS = 16` (0.603 m treads, 0.30 m risers), `VOM_ROW = 4` (portal still at v -9.49). Benches 0.25 m deep, back edge 0.12 m in front of the next riser. Aisle half-steps are riser / 2 (0.15 m); the flanking aisles beside the vomitories now cover rows 0-3. |
| 3 | medium | `STAIRS_U = [2.2, 40.75, 60.0, 97.7]`: the front wall and its rail run continuous across u 21.25 and 79.6. |
| 4 | medium | The `M_PressBox_Body` face at v -0.6 is `MAT_PrecastTan` (massing.py reassigns it after the build); glass stays on the field face only. Steel door (`MAT_MetalPanelDark`, 1.0 x 2.2 m) at deck level, u 49.5-50.5. |
| 5 | medium | New `GESLING_STADIUM_GATE`: `F_Gateway` (2 tan-brick piers 1.3 x 1.3 m, u 47.6-48.9 / 51.4-52.7 at v -103.0, top 17.92 with 0.2 m cast-stone caps to 18.12; brick cheek walls with cast-stone coping down the bank, 0.9 m over the stair line; a plaza landing and a 2.5 m stair of 12 risers in two flights with a 0.95 m landing, 16.85 to the track at 15.0, v -102.35..-98.6), `F_Gateway_gate_rails_detail` (`cm_collide = 0`: two green `MAT_DoorGreen` gate leaves with pickets, top rail 17.9; galvanised centre handrail), `SIGN_3` `(plaque)` in `MAT_ScoreboardRed` on the E pier's plaza face. Measured from `ref_site.json`: a flat run of returns at 17.86-18.11 over u 48.1-51.9, v -102.6..-103.4 (caps + gate top); plaza DEM 16.85 south of v -103.5; track 15.0 north of v -98.6; max-DSM ridges 1.0-1.5 m over the bare-earth ramp at u 47.5-49.0 / 51.0-53.0 (cheek walls) around a low channel at u 49.5-50.5 (the stair). The gateway sits at u 50, opposite the press box. Materials reuse West Wing's `MAT_BuffBrick` / `MAT_CastStone` and the shared `MAT_DoorGreen` values. The lidar can't separate one stair with a landing from the "two flights flanking a central block" seen in Google 3D h187; the model follows the lidar. |
| 6 | medium | Not in this lane (landscape). Unchanged: no `data/landscape/*.json` covers way/220799873; recorded in the manifest note for a landscape-area run. |
| 7 | low | 8 lites per band (`range(9)`, spacing / 8). The base panel stays tan (the 2015 photosphere reads tan; Google 3D reads cream; optional). |
| 8 | low | Tan 0.04 m skin on the garage side of the parapet (v -0.6..-0.56) from below the deck top (hidden in `M_DeckStrip_*`) to the cap at 27.83, u 0-99.9. |
| 9 | low | North mast poles start at z 27.2. |
| 10 | low | No change (scoreboard strip unconfirmed in current imagery). |
| 11 | low | No change (aisle layout above the vomitories unconfirmed). |
| 12 | low | The front wall starts at the cross-aisle (17.6) with no bottom face, so it no longer shares faces with the stand fronts or end caps. |

### Metrics after the fixes

- `hero.mjs verify gesling_stadium --ref .../ref_masked.json`: `iou_lidar_tolerant` 0.9732, `roof_residual_median_abs`
  0.170, `roof_residual_p95_abs` 0.305, 0 model-only cells, 29 lidar-only cells (the same garage stair-tower and tree
  cells). Gate ok; the only target missed is still the median, from the press-box roof slope (35 of 45 compared cells)
  and the stepped rake.
- `hero.mjs stats`: 16,524 triangles, 15 materials, `SHADOW` 1,736 / 3,000, `COLLIDER` 14,616 / 16,000 (no collapse).
- Pack (`--glass-id`): `public/models/gesling_stadium.glb` 552.3 kB, 8 meshes, 15 primitives, 16,488 tris, collider
  14,424, shadow 1,544, `ok: true`.
- `tree_hero_clash.py --hero gesling_stadium` (read-only, before integration): 5 lidar "trees" that are this hero's
  structures: t1980 / t1972 / t1965 / t1957 = south masts S1-S4, t1981 = the scoreboard. To be removed in
  `data/tree_overrides.json` at the integrate step (a shared file, not this lane).
