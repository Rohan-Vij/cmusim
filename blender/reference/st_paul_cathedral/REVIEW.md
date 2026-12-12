# Saint Paul Cathedral (`st_paul_cathedral`, OSM way/104431158): independent fidelity review

Reviewer pass 3, 2026-12-12. I did not build this model and changed nothing in it. The .blend was never saved: every check ran
headless (`blender -b`) from read-only scripts in `renders/review/`, none of which call `save_mainfile`. The renders and the
Chrome session each held a `render-lock.mjs` slot (`st_paul_cathedral`), released afterwards.
Plan numbers use the NOTES.md frame (TH = 5.4°, u ~east along Fifth Ave, v ~north along the nave, axis u −338.9).
Model: `ST_PAUL_CATHEDRAL` in `blender/st_paul_cathedral.blend` (64 mesh objects, 56,193 tris, 7 materials).

Evidence (in `renders/review/`):
- `hero.py verify` without the waiver (`verify_nowaiver.json`) and `hero.py stats` (`stats.json`).
- `audit.py` → `audit.txt`:
  - per-object bounds, materials, `cm_collide` and bottom vs DEM;
  - massing manifold check (all 50 closed);
  - same-facing coplanar scan;
  - lidar-only cell classification (`lidar_only.json`);
  - the real collider built in memory with `kit/proxies.build_all`;
  - walk profiles on the collider + `REF_terrain` to every door;
  - a 72-heading × 40-height horizontal hole probe.
- `glasscheck.py` / `glasscheck2.py` → `glasscheck.txt`: the gap from every glass face back to the opaque surface behind it.
- `probe_portalglass.py`, `probe_sw.py`, `probe_wstair.py`, `probe_slots.py`: targeted probes for the defects below.
- `multi.py`: WORKBENCH renders, backface culling on.
  - A top-down view (it renders with north at the bottom).
  - 8 obliques at 45° steps, 150 m out and 120 m up.
  - Eye level: `fifth_far`, `fifth`, `portals`, `stair`, both tower doors, the SE and SW corners, `craig`, `east_door`,
    `west`, `west_door`, `rear` and `rear_porch_ne`.
  - `spires`, `belfry_w`, `roof_se`, and a 410 m oblique (`far_ne_400`).
- Google Maps 3D (looked at only, never saved): obliques from the S, ESE and NW, with close zooms on the front, the east side and the
  west transept.
- Street View (looked at only, never saved): Dec 2024 from Fifth Ave head-on and from Fifth & Dithridge (SW), and Nov 2024 from
  N Craig St at the east transept.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof residual median 0.09, p95 0.21, bias +0.06 over 229 cells. 0 model-only cells. Model max 85.2 against DSM 84.99 and the published 247 ft (75.3 m above the 10.0 grade). Tolerant IoU 0.9069 misses the gate; the waiver holds (see "Lidar metrics"). The only roof misses are two cells at the nave/transept inside corners (defect 9). |
| Massing / silhouette | 4 | Google 3D agrees from S, ESE and NW: twin square towers to the balustrade, belfry, octagon and spire; gabled front between the towers; cross plan with 52° roofs and a hipped polygonal apse; four turrets with spirelets at the transept ends; lean-tos over the aisles; flat west chapel row; low rear annexes. Off: see-through slots between the four turrets and the transept (defect 3), a square chimney where the real stack is round (defect 6), and an attached NW block that nobody models (defect 4). |
| Facades | 4 | The Fifth Ave front reads right against Street View. It has three gabled portals with pinnacles and statues; the oak centre doors; the gallery arcade across the front; the great window with rose tracery under a crocketed gable with three lancets; tower doors with traceried tympana; paired lancets; the balustrade at 43.5; and the louvred belfry. The east side has the 5-bay aisle with tall 2-lights, the clerestory, and the transept door and great window. Deducted: the west aisle front left of the W tower is wrong, with a pointed window where the real front has a glazed door under a round window (defect 2). Tower stage 2 has a 2-light window, but the real one is a single lancet between statue niches (defect 8). |
| Roofs & ground contact | 4 | The roof planes fit the lidar, and the gable crosses, chimney and lean-to pinnacles are at the lidar heights. Every object's base is at or below the DEM: massing at 7.85, facades 0.35–0.6 m into grade, rail posts on the treads. No door floats or is buried. Deducted for the roof colour: blue-grey slate, where Google 3D shows dark brown-grey (defect 5). |
| Entrances & street | 4 | All eight modelled doors can be reached on the exported collider; the sampled walk lines and steps are listed under "Entrances" below. The tower doors sit on the 10.95 terrace behind 0.85–0.93 m planter edges, as in Street View, so you reach them along the terrace from the central flight. That is correct. Deducted because the west aisle's glazed door is missing (defect 2): it is at grade off the west drive and is probably the accessible entrance the NOTES could not find. The rear porch doors are still unsurveyed. |
| Model quality | 3 | Budgets pass: 56,193 tris (≤ 60k), 7 materials, so ≤ 8 primitives after pack. SHADOW 848 / 3000. COLLIDER 15,492 / 16,000 (upper decimated, walk zone 4.5 m exact). Glass naming ok, no degenerate faces, all massing closed. But 944 m² of window glass sits 3.1 cm over solid, uncut wall, and it will z-fight at the distances the spires are seen from (defect 1). There are also four 0.5–1.0 m see-through slots (defect 3). The collider has almost no headroom for fixes (defect 10). |
| Signs | 4 | `SIGN_1/2` are 12-tri flat panels on the strips beside the portal group. Each `text` is a `(...)` note because the wording is not legible: correct. The real boards are white with black text, and the model's are oak-brown (defect 7). |

## Lidar metrics (re-run, no waiver)

- `roof_residual_median_abs` 0.09, `roof_residual_p95_abs` 0.21, `roof_bias_median` +0.06.
- `iou_lidar_tolerant` 0.9069, `iou_lidar` 0.8451, `iou_osm` 0.9323.
- `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` **307**.
- `gate_missed` / `targets_missed`: [iou].

My classification of the 307 lidar-only cells, all in the ring outside the walls (none inside):

| Count | Class | What I found |
|---|---|---|
| 161 | multi-return (trees) | Trees. |
| 24 | > 14 m high | Single crowns, 14–18.7 m above grade, at u −367..−359 / v 261..307 and u −322..−311. These are the big trees beside the west tower and on the east lawn. Street View shows both. |
| 80 | "solid > 4 m" | Mostly the same trees (single returns), plus two real structures: an ~11.5–12 m block NW of the apse and a ~4.5 m link. Neither is in OSM (defect 4). |
| 32 | DSM only | |
| 10 | under 4 m | |

The waiver is justified. Its text should give the current count, 307 (NOTES' "Uncertainties" section still says 328).

## Prioritized defects

### HIGH

**1. Window glass is laid 3.1 cm over solid, uncut wall, so the stained glass will z-fight at the distances the cathedral is seen from.**
- **Where:**
  - Every `window()` / `lancet()` / `roundwin()` pane in `ST_PAUL_CATHEDRAL_WINDOW_DETAIL`. The cause is
    `pane(det, fr, arch_poly(...), 0.03, glass)` in `src/facades.py` line 309.
  - The panes lie over the massing faces (`M_Nave`, `M_Tower_W/E`, `M_FrontUpper`, `M_TransGable_W/E`, `M_Aisle_E`,
    `M_Annex_*`, `M_Ambulatory`, `M_Turret_*`, `M_Ledge_W`, `M_LeanTo_*`). The transept great windows lie over the
    limestone back panels in `WINDOW_DETAIL` itself.
  - The biggest panes are:
    - the transept great windows: 73.6 m² each, at (u −317.0 / −360.7, v 308.2), z 22.5–35.1;
    - the front great window: 50.0 m², (−338.9, 262.4), z 23.7–33.6;
    - the apse windows: 30.5 m² each;
    - the tower stage-3 lancets;
    - every clerestory and aisle window.
- **Evidence:**
  - `glasscheck2`: 136 stained-glass faces, 944 m² in all, have an opaque face 0.031 m behind them (123 faces), or 0.051 m
    (9) and 0.071 m (4). None of the glass sits in an opening.
  - The app's depth buffer is `THREE.WebGLRenderer` with no logarithmic or reversed depth, and the camera has near 0.1, far 4000
    (`src/main.ts:147-153`). The depth step is about d² / (0.1 · 2²⁴): 0.031 m at **230 m** and 0.095 m at 400 m.
  - The 85 m spires make this the most visible hero on this part of Fifth Ave, so it is seen from 200–1000 m. The hero LOD1 shell
    reuses the same geometry.
  - The 410 m oblique (`far_ne_400.png`) already shows streaking across the east great window.
  - This is the same defect as Cathedral of Learning defect 1, which was fixed there by tiling.
- **Fix:** never lay a pane over a face.
  - Preferred, and lidar-, shadow- and collider-neutral: knife each window outline (`arch_poly`) into the massing wall face it
    sits on, and give the inner face the glass material. The glass then is the wall surface, and the massing stays closed.
  - Keep the stepped `ring()` surrounds, mullions and tracery where they are. They project 0.14–0.3 m, which is far enough.
  - Do the same on the `WINDOW_DETAIL` back panels behind the transept great windows and the tympana: knife and re-material
    them, or drop the panel where the glass covers it.
  - Re-run `glasscheck.py`: no glass face should have an opaque face within 0.10 m behind it.
  - Check with a 400 m and a 800 m WORKBENCH oblique.

### MEDIUM

**2. The west aisle's Fifth Ave front (left of the W tower) has a pointed window where the real building has a glazed entrance under a round window.**
- **Where:**
  - The south face of the outer chapel row, `M_Aisle_W` at v 275.6, u −361.7..−357.85 (shared x ≈ −386, y ≈ 241), z 10–21.
  - `probe_sw.py` finds a single 10 m² `MAT_StainedGlass` pointed 2-light at z 14.6–18.1 (`WINDOW_DETAIL`). There is no door
    material on that face.
- **Evidence:**
  - Street View from Fifth & Dithridge (Dec 2024) shows, set back to the left of the W tower:
    - a glazed double door with a transom at sidewalk/drive level;
    - a round (rose) window above it;
    - a pointed hood over the window.
  - It sits off the drive between the cathedral and the rectory. The ground there is at about 10.1–10.2 (DEM), i.e. at grade.
  - The NOTES say OSM marks the cathedral wheelchair=yes and that no ramp was found on Fifth or Craig. This step-free door is the
    likely accessible entrance.
- **Fix:**
  - Replace the 2-light with:
    - a round window, about 2.2 m across, with a stone ring and spokes, centred about z 17.5;
    - under it, a glazed double door (`MAT_GlassDark` in oak or iron frames), about 2.0 m wide × 2.6 m high, with a 0.5 m transom.
      Sill at local grade + 0.15, with a 0.15 m threshold step. Use a pointed or segmental stone surround.
  - Add it to the NOTES "Entrances" table as the probable accessible entrance (west drive, step-free).
  - Keep the door leaves as `_DETAIL` / `cm_collide = 0` so the collider does not grow (defect 10).

**3. Four see-through slots, 0.5–1.0 m wide, between the transept-end turrets and the transept walls.**
- **Where:**

  | Turret | Slot | Height |
  |---|---|---|
  | `M_Turret_SE` | v 300.1..300.6, u −321.3..−317.0 | grade to 41.0 |
  | `M_Turret_SW` | v 300.0..300.6, u −361.1..−360.2 | grade to 41.0 |
  | `M_Turret_NE` | v 315.8..316.8 | open above the 17.6 annex top, to 41.0 |
  | `M_Turret_NW` | v 315.8..316.7 | open above the 17.7 annex top, to 41.0 |

- **Evidence:**
  - `probe_slots.py`: horizontal rays down the slot centre lines go 4.4 m deep to the lean-to below z 27. At z 30 they go 14 m
    to the nave wall (u −331.4 / −346.4).
  - The SE slot shows as a full-height black stripe beside the east transept door in `east_door.png`.
  - In Google 3D and Street View the turrets are engaged with the corners of the transept gable walls, with no gap.
  - The lidar (1 m cells) cannot resolve a 0.5 m gap, so closing the slots is lidar-neutral.
- **Fix:**
  - Extend each turret body in v to meet the transept wall: SE/SW to v 300.6, NE/NW to v 315.8. Wrap the facade skin, lancets
    and cornice round the new width, and keep the octagon and spirelet on their present centres.
  - Or add a filler block of the turret width and height in each slot.
  - Then re-run the slot probe: every ray should stop at the turret / transept line.

**4. An attached block NW of the apse and its link are in the lidar but in no OSM way, so the sim shows nothing there.**
- **Where:** a flat roof at z ≈ 25.9 (11.5–12 m above grade) at u −366..−354, v 330..341, and a ~4.5–5 m link at u −352..−344,
  v 328..336 (shared x ≈ −390..−377, y ≈ 297..304).
- **Evidence:**
  - Lidar-only cells at 11–12.3 m and 4.0–5.2 m high: (−360..−352, 328–336) and (−348, 328–336) in `audit.txt`.
  - `ref.json` neighbours list only the rectory (way/104431161), and no part in `public/data/buildings.json` contains those
    points.
  - Google 3D (S and NW obliques) shows a grey-roofed block joined to the cathedral there.
- **Fix:**
  - Because it is attached and not in OSM, either add a simple massing to this hero: `M_Annex_NW`, a flat box to 25.9 matched to
    the lidar, plus the 4.5 m link, in `MAT_Limestone` or a brick look matched to the imagery. Give it plain punched windows.
  - Or leave it out and tell the integrate step to add an override so the area is not left empty. Record the decision in NOTES.

### LOW

**5. Roof colour.**
- `MAT_Slate` (0.30, 0.32, 0.35) reads blue-grey. Google 3D shows the nave, transept and apse roofs as dark brown-grey. The
  orthophoto note in NOTES says the same.
- Fix: use a separate material (e.g. `MAT_SlateBrown`, about 0.29, 0.25, 0.22) rather than recolouring the shared `MAT_Slate`,
  because the runtime shares materials by name and colour. That makes 8 materials, still within the 8-primitive budget.

**6. Chimney shape.**
- `M_Chimney` (u −348.3..−345.2, v 322.0..325.1, to 45.2) is a square 3.1 m box, so it reads as a slab in `rear.png` and `spires.png`.
- Google 3D (NW and ESE) shows a round stone stack with a cap.
- Fix: a 12–16-sided cylinder about 2.8 m across with a 0.3 m cap band, keeping the 45.2 top.

**7. Notice boards are oak-brown.**
- `SIGN_1/2` (u −348.2..−347.0 and −330.8..−329.5, v 262.4, z 11.65–13.65) use `MAT_DoorOak`. The real boards are white/cream
  panels in stone frames.
- Fix: a light panel material, or reuse a light shared one. The `(...)` notes are right and should stay.

**8. Tower stage 2 front.**
- The model has a 2-light window with statues on the front buttresses (z ~23–30).
- Street View shows a single tall lancet flanked by canopied statue niches on each side.
- Fix: a 1-light lancet between two niche pairs, or leave it and record the simplification in NOTES.

**9. Nave/transept inside corners.**
- verify's two worst cells are 2 m low:
  - (−372, 268) → u −345.1, v 301.8: model 34.88 vs lidar 36.94;
  - (−361, 282) → u −332.9, v 314.7: model 35.12 vs lidar 36.67.
- Both are in the re-entrant corners where the clerestory parapet meets the transept. They are probably corner pinnacles or
  buttress tops.
- Fix: check a 0.5 m lidar section there (`sec.py`) and add the pinnacles if confirmed (detail, `cm_collide = 0`).

**10. The collider has no headroom.**
- 15,492 of 16,000 tris, with the upper part already collapse-decimated. The hole probe finds 22 rays above 28 m that pass
  through visual-only detail:
  - the octagon corner pinnacles at 54–60 m (u −356.8 / −321.0, v 270.4);
  - the front gable rakes at 37.6;
  - the turret spirelets.
- None of this matters for walking, but web-swing anchors on those pinnacles will miss.
- Fix: put every new part from defects 1–4 in `_DETAIL` collections or `cm_collide = 0` unless it must collide (the turret
  fillers and the NW block must). Re-run `hero.mjs stats` after each fix.

**11. Inferred parts (keep as noted).**
- Confirmed: the west transept door. It shows in Google 3D (NW oblique) as an arched door at the base of the west great window,
  so it is no longer only "by symmetry".
- Still unsurveyed: the rear porches `M_Porch_NW/NE`, and the window counts on the north side.

## Entrances (collider walk check, `audit.txt` WALK lines)

| Door | Sill | Walk result |
|---|---|---|
| Main centre portal (u −338.9, v 263.8) | 10.95 | Sidewalk 9.0 → lower flight 9.33 / 9.51 / 9.69 / 9.87 → landing 10.05 → 10.23 / 10.41 / 10.59 / 10.77 → terrace 10.95, with a 0.06 lip at the nosing, then the door. Max riser 0.18. Same at u −336.9 and at the side portals (u −344.15 / −333.65). |
| Tower doors (u −353.35 / −324.37, v 262.4) | 10.95 | On the terrace. The front edge drops 0.85–0.93 m to the planters, which matches Street View. Reached along the terrace (`terrace_along`: flat 10.95 from u −358.25 to −319.4). |
| East transept (u −317.0, v 308.2) | 10.95 | Craig St walk 8.6 → 0.165 risers to landing 10.125 → 0.165 risers to 10.95. |
| West transept (u −360.7) | 10.95 | Fine profile (`probe_wstair.py`): 10.29 / 10.455 / 10.62 / 10.785 / 10.95, all 0.165. |
| Rear porches | NW 10.35, NE 10.21 | One 0.23–0.25 m step from grade. |
| West aisle glazed door | — | **Missing** (defect 2). |

No rail or lip blocks any approach: the handrails are in `RAIL_DETAIL`, outside the collider.

## Registration note

`public/data/buildings.json` nests the nine OSM parts `way/104431158#auto0..8` inside the building `way/104431158`, so registering
the hero on `way/104431158` replaces them all. `hideProcedural: []` is right, as NOTES says. The rectory (way/104431161 and
its two auto parts) is its own hero and is not touched here. Manifest: `"cmu": false`.

## Fixes after review (export pass, 2026-12-12)

All fixes are scripted in `src/massing.py` and `src/facades.py` (`facades.py` re-runs the massing in-process, knifes the panes and
saves). The pre-fix scripts are kept as `src/*_prefix.py.bak`. Check scripts and renders are in `renders/fixes/`
(`check_fixes.py`, `walk_fixes.py`, `multi.py`; every render held the `st_paul_cathedral` render lock and released it).

| # | Defect | Fix | Check |
|---|---|---|---|
| 1 | Glass 3.1 cm over solid wall | `knife_panes()`: each pane is cut into the massing face it lies on and becomes that face (glass shares the hole's vertices). 221 panes in 104 faces, including the tympana, the glazed side-portal doors and the belfry / octagon louvres. Only the 8 spire lucarne louvres are on no massing face (loose, 0.15 m out). Duplicate end faces removed: `M_Transept` now runs between the gable walls | `check_fixes.py`: 0 glass faces with an opaque face 5 mm to 10 cm behind (was 136 faces, 944 m²); every massing object closed; every mesh has UVs. `far_ne_400.png` / `far_ne_800.png` show no streaking in the windows |
| 2 | West aisle front: window instead of door | Glazed double door, 2.0 × 3.1 m with transom, at grade + 0.15 under a 2.2 m round window with spokes and a pointed hood; oak stiles and stone surround are trim detail; threshold step collides; the water table stops at the surround | `sw_door.png`; `walk_fixes.py`: from Fifth Ave along u −359.2 the largest step is 0.178 m and the walk stops at the door (v 275.4) |
| 3 | Turret slots | Turret bodies run in v to the transept walls (S to 300.6, N from 315.8), cornices and water tables wrap them; the SE lean-to meets its turret (was a 0.1 m slit) | `probe_slots.py`: all 48 rays stop on the turret faces |
| 4 | NW block not in OSM | Not modelled: it lies at y 297–312, beyond the AOI north edge (y 280 in `pipeline/config.py`), where no OSM building is loaded anywhere; its outline also runs past the lidar crop. Recorded in NOTES | — |
| 5 | Roof colour | `MAT_SlateBrown` (0.29, 0.25, 0.22) replaces `MAT_Slate` on this hero only (the shared material is untouched) | `chimney.png` |
| 6 | Square chimney | 16-sided round stack, 2.84 m across, top 45.2, cap band in trim | `chimney.png` |
| 7 | Brown notice boards | `MAT_SignWhite` panels in limestone frames; `(...)` notes kept | 8 materials, pack 7 visual primitives |
| 8 | Tower stage 2 | Single tall lancet between two canopied statue niches (front faces) | `tower_front_w.png` |
| 9 | Inside-corner roof cells | Four pinnacles to 37.3 at the nave/transept re-entrant corners (lidar blobs 36.9–37.3, ~1 m wide) | worst cells now 36.08 vs 36.94 / 36.67 (were 34.88 / 35.12) |
| 10 | Collider headroom | Every new part is trim detail except the turret bodies and the threshold step; the knifed glass dissolves back into the walls in the proxies | collider 15,492 / 16,000 (unchanged), shadow 918 / 3,000 |
| 11 | Documentation | NOTES: waiver count, west transept door confirmed, west side door added to the Entrances table, rear porches still unsurveyed | — |

Triangle budget: the knife adds about 2.9k triangles, paid for by 2-segment arcade arches and a wider tower / belfry
balustrade pitch. Final: 58,062 triangles in Blender, 58,038 after pack, 8 materials (7 visual primitives + sign nodes).

Verify after the fixes (`--accept-iou`): roof median 0.09 m, p95 0.21 m, bias +0.06, tolerant IoU 0.9075, 305 lidar-only cells,
0 model-only cells, model max 85.2 (DSM 84.99). `targets_missed`: IoU only (waived, see NOTES).
