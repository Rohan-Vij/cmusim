# St. Nicholas Greek Orthodox Cathedral (`st_nicholas_cathedral`, OSM way/121054622): independent fidelity review

Reviewer pass 3, 2026-12-12. I did not build this model and changed nothing in it. The .blend was never saved: every check
ran headless (`blender -b`) from read-only scripts in `renders/review/`, and none of them calls `save_mainfile`. The renders
and the Chrome session each held a `render-lock.mjs` slot (`st_nicholas_cathedral`), and the slot was released afterwards.
Plan numbers use the NOTES.md frame: TH = 5.0°, +u about east along Forbes, +v about north along Dithridge, and the
sanctuary axis is v −22.65. Model: `ST_NICHOLAS_CATHEDRAL` in `blender/st_nicholas_cathedral.blend` (51 mesh objects,
19,142 tris, 8 materials). Not CMU (`cmu:false`). The building's 4 OSM parts (`way/121054622#auto0..3`) are auto-split
parts of the one way, and the hero replaces all of them.

**Current state.** The building is still the cathedral. Google Maps lists it as an open Greek Orthodox church. Street
View from Forbes (Sep 2026) shows the building unchanged, and Dithridge (Nov 2024) still has the frieze inscription and
the Greek plaque. I found no sign of a sale or conversion.

Evidence (in `renders/review/`):
- `hero.mjs verify`, re-run with the same `--accept-iou` text, writes `hero/verify.json`. `hero.mjs stats` writes `hero/stats.json`.
- `audit.py` → `audit.txt` (adapted from the First Baptist review):
  - per-object bounds, materials and bottom vs DEM;
  - massing manifold check;
  - coplanar-face scan;
  - lidar-only classification (`lidar_only.json`);
  - the real collider built in memory with `kit/proxies.build_all`;
  - 16 walk profiles on collider + `REF_terrain`;
  - a 72-heading × 24-height hole probe.
- `glasscheck2.py` → `glasscheck2.txt`: samples every glass triangle for opaque faces within 0.12 m behind it.
- `rt_terrain.mjs`: the runtime terrain (`public/data/terrain.u16d.bin`, decoded as in `src/data.ts`), sampled at every
  stair foot and sill.
- `multi.py`: WORKBENCH renders with backface culling on:
  - `top` and 8 obliques (`obl000`–`obl315`);
  - eye level: `dithridge_front`, `portico_steps`, `portico_door`, `glass_419`, `dithridge_n`, `forbes_sw`, `forbes_mid`,
    `forbes_se`, `wing_doors`, `east_lot`, `hall_ne`, `hall_n`, `roof_nw`;
  - close-ups `attic_sw` and `attic_nw`;
  - `sv_*` cameras placed from the pano lat/lon. These land 8–16 m closer to the building than the real panos, because
    Google's pano positions do not line up with the lidar frame, so they are only rough framing aids.
- Google Maps 3D (looked at only, never saved): near top-down, and obliques from the SW (45°) and SE (315°), plus the
  default tilted view from the S.
- Street View (looked at only, never saved):
  - Dithridge in front of the portico (Nov 2024), wide, then turned NE onto the doors and plaque, then onto the glass
    entrance and ashlar block;
  - 4501 Forbes (Sep 2026);
  - the east service lot (Nov 2020), looking W and SW;
  - 4536 Filmore St (Nov 2024), looking S at the hall, wide and at 40° FOV.

The WORKBENCH renders show radial light streaks on the ground and the east wing roof. These are Workbench shadow volumes
on open detail meshes. The runtime uses shadow maps from `SHADOW_<SLUG>`, so they are not a model defect.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | The roof fit is excellent: residual median 0.028, p95 0.327, bias +0.007, `cells_model_only_beyond_1m` 0. Model max 24.50 (the bronze cross) against a DSM max of 24.13. `iou_lidar_tolerant` is 0.9465. That is below the 0.95 gate (waived with `--accept-iou`) and below the 0.97 target. My own classification of all 134 lidar-only cells backs the waiver (table below): none of them is building. Deducted because the porch floor (6.9), the column size and the 11-riser flight are Street View estimates, not lidar measurements. My riser count from the Nov 2024 pano (about 8 risers to an intermediate tread, then 2–3 more where the walk drops toward Forbes) is consistent with the model, but not a measurement. |
| Massing / silhouette | 4 | Google 3D matches from above, the SW and the SE: <br>• truncated-hip sanctuary roof with a gabled E–W monitor; <br>• copper-green cornice edge; <br>• brick chimney at the deck's SE corner; <br>• white roof unit on the front bay; <br>• stone balustrades at the front bay's NW/SW corners behind the pediment; <br>• the hipped east wing with its N–S gable; <br>• the tall beige connector block on Dithridge; <br>• the flat rear block with its cluster of rooftop units; <br>• the large flat one-storey hall on the Filmore lot. <br>Deducted for `M_HallCanopyN` (defect 1), which is a parked vehicle in the lidar, not part of the building. |
| Facades | 4 | **West temple front** (Street View, Nov 2024): six fluted Ionic columns, the frieze inscription, raking cornices with dentils, a carved tympanum emblem, the arched fan window over the doors, lower pedimented and upper flat-hooded side windows, globe lamps on the cheek blocks, brass handrails on the centre bays, and the plaque with the carved cartouche above it to the right of the doors. All match. <br>**Forbes side** (Sep 2026): limestone front bay with side door and gabled hood, the great window (apex ≈16.4, springing ≈13.6, sill ≈9.2 scaled from the pano, against 16.3 / 13.3 / 9.4 in the model), the rusticated basement with barred windows, the pedimented brick pavilion, the flat middle with an arched doorway, and the pedimented east bay with two plank doors. All match. <br>**East (lot) wall** (Nov 2020): arched-over-rectangular bays at both ends with the great arched window between. This matches. <br>Deducted for the hall's north wall (defect 1), the plaque (defect 3) and the simplified fire escape (defect 5). |
| Roofs & ground contact | 4 | Every ground-touching object's base is at or below the DEM: massing 1.1–3.8 m below, facade claddings 0.27–1.5 m below, door slabs and rails within 0.02 m. There is no buried glass, and no glass z-fight (`glasscheck2`: 176.7 m² sampled, 0 candidates). Deducted for the brick-coloured sliver on the attic behind the pediment (defect 2). Also, the No. 419 landing sits within ±2 cm of the runtime terrain, and the hall east sill is 8 cm under it (defect 4). |
| Entrances & street | 4 | All 8 entrances in NOTES are reachable on the exported collider (walk table below). The largest riser on any approach is 0.184 m, every walk ends at the door face, and the hole probe found 0 holes (72 headings × 24 heights). The main portico and the glass entrance No. 419 read clearly from the Dithridge sidewalk (`dithridge_front`, `glass_419`). Deducted because the hall's north entrance is in the wrong place, under a canopy that does not exist (defect 1). |
| Model quality | 4 | Budgets pass: 19,142 / 60,000 tris, 8 materials (so ≤ 8 primitives after pack), SHADOW 1,068 / 3,000, COLLIDER 11,060 / 16,000. Glass naming is ok. The windows are knifed into the massing (58 panes), so there is no glass-over-wall z-fighting. Small issues: <br>• the coplanar attic / front-bay-roof faces (defect 2); <br>• 2 degenerate faces in `M_BackBlock`; <br>• `M_Column_1..6` are open tubes (16 non-manifold edges each, no end caps) (defect 6); <br>• tiny copper ridge-roll end caps flush with the pediment and front-bay gable faces (0.06 × 0.24 m). <br>The other coplanar hits are inward-facing, same-material, or bounding-box false positives around knifed panes. |
| Signs | 4 | All four `SIGN_` panels are plain 12-tri boxes with `text`. `SIGN_1` (the frieze "ST. NICHOLAS GREEK ORTHODOX CHURCH") matches Street View word for word, and sits 4 cm proud of the frieze (17.82–18.38). `SIGN_2` (ashlar block) and `SIGN_3` ("419") are plausible. `SIGN_4` is a note, although the plaque is legible (defect 3). |

## Lidar metrics (re-run)

- `iou_lidar_tolerant` 0.9465, `iou_lidar` 0.8958, `iou_osm` 0.9011.
- `roof_residual_median_abs` 0.028, `roof_residual_p95_abs` 0.327, `roof_bias_median` 0.007.
- `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 134.
- `gate_missed`: none (IoU waived). `targets_missed`: `iou_lidar_tolerant 0.9465 (>= 0.97)`.
- Worst residuals, up to +1.4 m, are on cells half off the edges of `M_BackParapet`, `M_Unit_1` and `M_Unit_4`
  (u −378..−365, v −8..0). These are 1 m DSM edge-alignment effects, not missing volume.

The 134 lidar-only cells, all in the ring outside the walls:

| Count | Class | What it is |
|---|---|---|
| 97 | multi-return (tree) | The Forbes Ave crowns over the south lawn (v −35..−39), the yellow tree in front of the ashlar block, and the lot tree NE of the hall. |
| 14 | DSM only | Smear from the same crowns. |
| 8 | > 14 m (crown) | Tops of the Forbes crowns. |
| 7 | "solid" > 4 m | 4 are at u −399.4..−398.3, v 1.7..2.8, 13.5–13.7 (7.4 m above grade, about 20 returns each, spread ≤ 1.3 m). That is the crown of the yellow tree in front of the ashlar block (Street View Nov 2024: a yellow-leafed tree right there). The others are a Forbes crown edge (u −389.8, v −38.2), the lot tree (u −358.8, v 40.4) and the wooden utility pole in the east lot (u −354.9, v −18.1, single return). |
| 8 | under 4 m | 4 are portico-step cells at u −401..−400, v −30..−29, 3–3.9 m above the treads, multi-return. These are the south lamp and shrubs at the cheek block. The rest are entrance shrubs and the pole. |

None of them is building. The waiver holds.

Tree note for the integrate step: the Sep 2026 Forbes pano shows open lawn in front of the east wing, so I agree that the
16–20 m crown the lidar saw at u −366..−358, v −35.5..−39 is gone. Google 3D still shows it because that mesh is older.

## Entrances (walk profiles on the in-memory collider + terrain, `audit.txt` WALK / WALKMAX)

| # | Door | Approach | Largest step | Result |
|---|---|---|---|---|
| 1 | Main doors (portico) | v −22.65, −22.0 and −23.4 from the Dithridge walk (4.75) | 0.184 | 11 risers from tread 4.877 to the porch at 6.9, which reaches the door face at u −394.6. ✓ The outer bays (v −29.65 / −15.65) climb the same way. At the south end two extra treads (4.509, 4.693) meet the lower walk. At the north end the bottom 3 treads are below the rising walk, which is correct for a flight on a slope. |
| 2 | Glass entrance No. 419 | v −7.4 / −9.0 from u −402 (5.64) | 0.145 | Five 0.166 risers to the 6.65 landing, then the storefront face at u −392.85. ✓ (see defect 4 on the terrain) |
| 3 | Forbes side door (front bay) | u −390.6 from the Forbes lawn | 0.02 on the walk | Grade rises 3.89 → 4.52 to the sill (4.47) and stops at the wall at v −34.45. ✓ The 2.35 "step" in WALKMAX is the stone hood at 6.75, which the zcap probe line caught. It is not a floor. |
| 4 | Wing arched doorway | u −366.8 | 0.012 | At grade, door face at v −34.3. ✓ The sill is 3 cm under the runtime terrain. |
| 5 | East-bay plank doors (2) | u −362.6 / −359.7 | 0.025 | At grade, with step slabs flush. ✓ |
| 6 | Rear-block service door | v −3.8 from the east lot | 0.07 | Slab 5.383 over terrain 5.31–5.38, then the door face at u −358.9. ✓ |
| 7 | Hall north door | u −374.0 from the Filmore lot | 0.09 | Slab 6.582, door face at v 34.0. ✓ It walks, but the door is in the wrong place (defect 1). |
| 8 | Hall east door | v 28.2 from the east lot | 0.07 | Slab 6.439, door face at u −358.9. ✓ |
| — | Dithridge walk, v −40 → 6 at u −403 | | 0.038 | Clear along the whole front. Nothing of the model sticks out into the sidewalk. |

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The hall's north canopy is not in the real building. It is a parked vehicle in the lidar, and the north door is
in the wrong place.**
- **Where:**
  - `M_HallCanopyN` (massing, so it is also in the shadow proxy and the collider): u −376.4..−370.7, v 34.0..36.9,
    z 8.95–9.45.
  - Its two posts in `ST_NICHOLAS_CATHEDRAL_RAIL_DETAIL`, at about u −376.2 / −370.9, v 36.7.
  - The steel double door 1.9 × 2.15 at u −374.0 (sill 6.59) and its slab, in `_WINDOW_DETAIL` / `_FACADE_N`, together
    with the knifed pane in `M_Hall`.
- **Evidence:**
  - Street View, Nov 2024, from 4536 Filmore St looking S, wide and at 40° FOV. The hall's north wall is a plain tan
    block wall with a metal coping and three small wall lights (near each end and one about a third of the way in from
    the east). It has no canopy and no centre door.
  - There is a single steel door about 1.1 m (centre) from the NW corner, at u ≈ −381.3, roughly 1.0–1.2 m wide.
  - Something door-like sits near the NE end at u ≈ −361.5, but parked cars hide it, so it is uncertain.
  - NOTES.md already records that the Nov 2020 pano shows the same: a single door near the west end and no canopy.
  - The "canopy" returns are 2.55–3.05 m above the lot and 5.7 × 2.9 m in plan. That matches a high-roof van or box
    truck parked against the wall during the 2024 flight.
  - In `hall_n.png` and `hall_ne.png` the canopy and the centred double door are the first things a player sees from the
    Filmore lot.
- **Fix:**
  - In `src/facades.py` (and `massing.py` if that is where it is created), delete `M_HallCanopyN`, its posts and the
    centre double door with its slab.
  - Knife a single steel door, 1.0 × 2.15, into `M_Hall`'s north face centred at u ≈ −381.3. Set its sill to the DEM
    there (≈ 6.5; take `REF_terrain`) and give it a flush 0.05 m slab.
  - Optionally add a second single door at u ≈ −361.5, and record it as uncertain in NOTES.
  - Move the wall lights to u ≈ −381.3 (over the door), about −370 and about −360.5.
  - Re-run `hero.mjs verify` with the waiver text extended by "a parked vehicle against the hall's north wall (u −376..−371,
    v 34–37, 2.6–3.0 m above the lot)". The cells it leaves become lidar-only.
  - Update the NOTES Entrances table, row 7.

**2. A brick-coloured sliver shows on the limestone attic above the portico's raking cornice.**
- **Where:**
  - `M_FrontBayRoof` (its west gable face, `MAT_BuffBrick`) is coplanar with `M_FrontAttic`'s west face (`MAT_Limestone`)
    at u −394.6. The overlap is 3.15 × 21.4 m, centred at v −22.65, z 19.97.
  - It is also coplanar with `M_Sanctuary`'s west face along the band z 18.9–19.0.
- **Evidence:** `attic_sw.png` shows a tan diagonal band on the attic face just above the south raking slope, at about
  v −33..−26, z 19.3–21.5. It can be seen from the Forbes/Dithridge corner and from every SW oblique. In the runtime this
  will flicker between the two colours as the view moves.
- **Fix:** In the massing builder for `M_FrontBayRoof`, start it at u −394.4 (0.2 m behind the attic face) so that the
  attic covers its gable end. Or delete that west gable face, or assign it `MAT_Limestone`. Re-check `attic_sw` /
  `attic_nw`, and check that verify is unchanged (it will be: plan cells only).
  - While there, look at the dark slot in `attic_nw.png` under the north balustrade block, where the sanctuary cornice
    return meets the portico entablature (about u −394.6..−393.5, v −12.3..−11.0, z ≈ 18.9–19.05). It looks like a small
    gap between the two corona blocks. Close it if it is.

### LOW

**3. The bronze plaque (`SIGN_4`) is legible and has the wrong shape.**
- **Where:** `SIGN_4` in `_TRIM_DETAIL`, at u −394.64, v −26.2..−25.6, z 8.3–9.1 (a 0.6 × 0.8 portrait panel). Its text
  is the note "(... wording not legible ...)".
- **Evidence:** Street View, Nov 2024, Dithridge pano turned to heading 40, 55° FOV. Right of the main doors is a dark
  landscape plaque, about 1.3–1.4 × 0.5–0.55 m, with gold letters reading **ΑΓΙΟΣ ΝΙΚΟΛΑΟΣ / ΕΛΛΗΝΙΚΟΣ ΟΡΘΟΔΟΞΟΣ /
  ΚΑΘΕΔΡΙΚΟΣ ΝΑΟΣ**, with small crosses at the ends of the lower lines. Its top is about 0.3 m below the door head (≈ 9.9),
  and the carved cartouche with an open book sits directly above it.
- **Fix:**
  - Rebuild `SIGN_4` as a box of about 1.35 × 0.52 m, centred on the same v (≈ −25.9) at z ≈ 9.35–9.87, with the
    cartouche above it.
  - Set its `text` to `ΑΓΙΟΣ ΝΙΚΟΛΑΟΣ\n^ΕΛΛΗΝΙΚΟΣ ΟΡΘΟΔΟΞΟΣ\n^ΚΑΘΕΔΡΙΚΟΣ ΝΑΟΣ`.
  - Style hand-off for `data/signs.json`: `{ font: serif, colour #d6b65f, background #1b1815, align center, effect raised }`.
    The `serif` stack (Georgia / Times New Roman) has Greek glyphs.

**4. The glass-entrance landing is level with the runtime terrain, and two sills sit slightly below it.**
- **Where and evidence** (`rt_terrain.mjs` on `public/data/terrain.u16d.bin`):
  - The No. 419 landing at 6.65 (u −397..−392.85, v about −10..−4.6) is within ±2 cm of the terrain (6.633–6.665). This
    will z-fight with the ground.
  - The first and third treads (5.819, 6.152) are 6–7 cm under the terrain (5.883, 6.218).
  - The hall east door sill (6.35) and slab (6.439) are 8 cm / 0 cm against a terrain of 6.43.
  - The wing arched doorway sill (3.95) is 3 cm under 3.982.
- **Fix:**
  - Raise the No. 419 landing and storefront sill to 6.70, and re-spread the five risers from 5.90 (about 0.16 each).
    The DEM foot is 5.88.
  - Raise the hall east sill and slab to 6.47.
  - Raise the wing doorway sill and threshold to 4.00.
  - Alternatively, leave these to the landscape spec for the Dithridge frontage, which can flatten the terrain under the
    flight. Say which in NOTES.

**5. The east fire escape is simplified and runs the wrong way.**
- **Where:** `_RAIL_DETAIL`: landing at 10.4 (v −33.6..−27.2), stair down to a landing at 7.75 (v −23.2..−21.0).
- **Evidence:** Street View, Nov 2020, east lot, headings 230 and 265. The upper landing is on the north part of the wall,
  near the great window's springing. A stair drops south past the great window to a lower landing at about the
  basement cap (≈ 8.5), near v ≈ −30, where the A/C unit hangs. A second short flight connects the two. The model's
  escape climbs the other way and ends in mid-air at 7.75.
- **Fix:** Mirror the layout:
  - upper landing at about 11.8, v −17..−11;
  - a flight down toward −v to a mid landing in front of the great window (≈ 10.0);
  - a second flight to a lower landing at about 8.5, v −33..−28.
  It does not collide (`cm_collide = 0`), so this is visual only.

**6. The columns are open tubes, and `M_BackBlock` has 2 degenerate faces.**
- **Where:** `M_Column_1..6` (16 non-manifold edges each: no top or bottom caps, z 7.4 / 16.05). `M_BackBlock`
  (2 faces with area < 1e-6).
- **Evidence:** `audit.txt` MASS / DEGEN. The bases and capitals in `_PORTICO_DETAIL` hide the open ends, so nothing
  shows. They are in the collider and shadow sources, where an uncapped tube is harmless today.
- **Fix:** Cap both ends of each column shaft (an n-gon fill, about +28 tris each). Dissolve the 2 degenerate faces in
  `M_BackBlock` (`bmesh.ops.dissolve_degenerate`, dist 1e-5).

**7. Copper ridge-roll end caps are flush with the gable faces.**
- **Where:** `_ROOFS`. The portico ridge roll's west cap is flush with `M_PorticoRoof`'s pediment face at u −398.3
  (apex, about 22.6). The front-bay ridge roll's cap is flush with `M_FrontBayRoof` at u −394.6. Each overlap is
  0.06 × 0.24 m.
- **Fix:** Pull each roll back 0.02 m from its gable face (or forward 0.02 m past it), so that the cap does not
  z-fight at the pediment apex under the cross.

## Not defects (checked)

- **Porch floor 6.9 and the 11-riser flight.** The DEM under the porch is interpolated (6.2–6.3 on the axis but
  4.8–5.2 at v −29.65), so it cannot settle the height. The Nov 2024 pano shows about 8 risers down to an intermediate
  tread and 2–3 more at the south end, which is consistent with the model.
- **The front bay's balustrade blocks reaching 22.0.** The lidar measures this height. Street View from Forbes puts
  their top at about 21.0–21.5, which is within the perspective error.
- **`SIGN_2` wording on the ashlar block.** It is partly hidden by the yellow tree in the Nov 2024 pano. The parts I
  could read ("ST. NICHOLAS GR…", "ORTHODOX …") agree with NOTES.
- **The hall's east coping.** NOTES mentions a white bracketed cornice in the 2020 pano. The model has a plain metal
  coping, which matches the north wall in the Nov 2024 pano. I did not see the east face in 2024.

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted and re-runnable: `src/massing.py` and `src/facades.py` (`facades.py` re-runs the massing
in-process and saves). The pre-export copies are `src/*_preexport.py.bak`. The evidence is in `renders/export/`:
- `audit_after.py` → `audit_after.txt`: the review audit, with the hall walk moved to the new door and two more No. 419 walks.
- `rt_probe.mjs`: runtime terrain samples.
- `multi_x.py`: renders `attic_sw`, `attic_nw`, `hall_n`, `hall_ne`, `east_lot`, `glass_419`, `portico_door`, `slot_nw`,
  `slot_n`, `plaque` and `fire_escape`, made under the render lock.
- `pick.py`: ray picks through the `slot_nw` pixels.

| # | Defect | Fix |
|---|---|---|
| 1 | Hall canopy was a parked van | **Fixed.** `M_HallCanopyN` is no longer built (`massing.py`). The canopy posts, the centre double door, its slab and its knifed pane are gone. A single steel door, 1.0 × 2.15 (`MAT_DarkBronze`), is knifed into `M_Hall`'s north face at u −381.3, with a flush slab at 6.489 (runtime terrain 6.43) and a head and jambs. Three wall lights at u −381.3, −370.0 and −360.5. The uncertain second door at u −361.5 is not modelled. The verify waiver now names the vehicle. |
| 2 | Brick sliver on the attic | **Fixed.** `FRONT_BAY.u0` is −394.4, so the attic covers the front-bay gable. `attic_sw.png` shows clean limestone, and the audit no longer lists the FrontBayRoof / FrontAttic coplanar pair. The "dark slot" in `attic_nw` is not a gap: `pick.py` hits `M_Sanctuary`'s west face at u −394.6, z 18.3–18.4, in shadow under the cornice return's soffit (a 0.15 m recess between the frieze and the return). No change. |
| 3 | `SIGN_4` plaque | **Fixed.** Dark bronze landscape panel 1.35 × 0.52 centred at v −25.9, z 9.35–9.87, text `ΑΓΙΟΣ ΝΙΚΟΛΑΟΣ\n^ΕΛΛΗΝΙΚΟΣ ΟΡΘΟΔΟΞΟΣ\n^ΚΑΘΕΔΡΙΚΟΣ ΝΑΟΣ` (the pack report carries it intact). The carved cartouche moved up above it (centre z 10.42). **Style hand-off for `data/signs.json`** (a shared file, not edited here): `"SIGN_4": { font: serif, colour #d6b65f, background #1b1815, align center, effect raised }`. |
| 4 | Sills and treads vs runtime terrain | **Fixed in the model** (the landscape spec doesn't need to flatten anything). `facades.py` now decodes `public/data/terrain.u16d.bin` (as `src/data.ts`) and sets door sills and slabs at max(DEM, runtime) + 0.03 over the slab. **No. 419:** sill and landing 6.70 (runtime 6.63–6.67), landing out to u −397.3. Three 0.16 risers on 0.42 treads (6.54 / 6.38 / 6.22), each ≥ 5 cm over the runtime terrain at its back edge, then further 0.16 treads only where the walk is lower. These are worked out in 0.75 m strips across the width, because the walk falls about 0.15 to the south, and an extra tread is skipped if it would lie within 3 cm of the ground. Walks at v −5 / −7.4 / −9 / −10: largest step 0.16–0.24. (The 0.31 that WALKMAX reports at u −397.2 is the probe sampling the landing/tread seam.) **Hall east:** slab 6.488 (runtime 6.42). **Wing arched doorway:** sill 4.01 (runtime 3.98). **Forbes side door, plank doors, rear service door:** slab tops now at the highest runtime/DEM point under the slab + 0.02–0.03 (rear service 5.45, plank doors 3.95 / 3.92). |
| 5 | Fire escape the wrong way round | **Fixed.** Upper landing 11.8 (v −17..−11), a flight down to the −v side, a mid landing 10.0 in front of the great window (v −23.9..−20.1), a second flight, and the lower landing 8.5 (v −33..−26.6) on two legs to the ground. Stringers, treads, stair and landing rails, and wall brackets. All of it is still `_RAIL_DETAIL` (no collision). See `fire_escape.png`. |
| 6 | Open column tubes, `M_BackBlock` slivers | **Fixed.** Each column is now one closed 3-ring solid (audit: non-manifold 0). `knife_panes` now runs `dissolve_degenerate` and a sliver fixer: a zero-area face is removed by splitting the long edge at its lying-on vertex and welding (6 in `M_Sanctuary`, 3 in `M_BackBlock`). Audit DEGEN: none. |
| 7 | Ridge-roll end caps flush | **Fixed.** The portico roll is pulled 0.02 back from both gable faces. The front-bay roll starts inside the attic coping (u −393.45) and stops 0.02 short of its east gable. |

**After the fixes** (`hero.mjs verify` with the extended waiver, then `stats`, `export` and `pack --glass-id`):
- Verify: `iou_lidar_tolerant` 0.9427 (was 0.9465; the van cells are now lidar-only, 144 cells), roof median 0.028,
  p95 0.327, `cells_model_only_beyond_1m` 0. `targets_missed`: IoU only, waived.
- Stats: 19,574 triangles, 8 materials. `SHADOW` 776 / 3,000, `COLLIDER` 11,154 / 16,000 (not collapsed).
- Audit: hole probe 0 holes, every door walk ends at the door face. `public/models/st_nicholas_cathedral.glb` is
  561 kB with 8 meshes / 8 primitives, 19,526 tris; `hero/pack.json` ok.
