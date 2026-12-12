# St. Paul Cathedral Rectory (`st_paul_cathedral_rectory`, OSM way/104431161): independent fidelity review

Reviewer pass 3, 2026-12-12. I did not build this model and changed nothing in it. The .blend was never saved: every check ran
headless (`blender -b`) from read-only scripts in `renders/review/`, none of which call `save_mainfile`. Every render and the
Chrome session held a `render-lock.mjs` slot (`st_paul_cathedral_rectory`), released afterwards.
Plan numbers use the NOTES.md frame (TH = 24°, u ~ENE from Dithridge toward the cathedral, v ~NNW along Dithridge).
Model: `ST_PAUL_CATHEDRAL_RECTORY` in `blender/st_paul_cathedral_rectory.blend` (25 mesh objects, 10,962 tris, 7 materials).

Evidence (in `renders/review/`):
- `hero.py verify` without the waiver (`verify_nowaiver.json`) and `hero.py stats` (`stats.json`).
- `audit.py` → `audit.txt`:
  - per-object bounds, materials, `cm_collide` and bottom vs DEM;
  - massing manifold check (all 15 closed);
  - same-facing coplanar scan;
  - lidar-only cell classification (`lidar_only.json`);
  - the real collider built in memory with `kit/proxies.build_all`;
  - walk profiles on the collider + `REF_terrain` to every door;
  - a 72-heading × 32-height horizontal hole probe (0 holes).
- `normals.py` → `normals.txt`: no flipped faces in any massing object.
- `glasscheck.py` → `glasscheck.txt`: the gap from every glass face to the opaque surface behind it.
- `probe_doors.py` / `probe_sills.py` → `probe_doors.txt` / `probe_sills.txt`: door-leaf bounds, horizontal rays at the doors,
  and fine top-surface profiles across each threshold on the real collider.
- `multi.py`: WORKBENCH renders, backface culling on.
  - Top-down and 8 obliques at 45° steps.
  - Eye level: `dith_porch`, `dith_cross`, `dith_sw`, `dith_n`, `fifth`, `north`, `garden`, `garden_se`, `porch_close`,
    `porch_in`, `side_door`, `north_door`.
  - Roof: `roof_nw`, `roof_close_nw`, `roof_close_ne`, `roof_top_nb`.
  - With `--cath`, `public/models/st_paul_cathedral.glb` is imported in memory for `ctx_se` and `ctx_gap`, and the script
    prints the smallest distance between the two heroes.
- Street View (looked at only, never saved): Nov 2024 from across N Dithridge St opposite the porch (heading ~66), and from the
  north at 128 N Dithridge (heading ~140).
- Google Maps 3D (looked at only, never saved): top-down, an oblique from the south, and an oblique from the garden (east).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.02, p95 0.385, bias −0.01 over 98 cells. 0 model-only cells. Model max 26.2 vs DSM 26.21. Tolerant IoU 0.758 misses the gate, but none of the lidar-only cells is building (see "Lidar metrics"), so the waiver in NOTES holds. The cathedral hero is 22.95 m away at its closest point, (−387.2, 241.4): the two do not touch or overlap. They share material names. |
| Massing / silhouette | 4 | Google 3D agrees: a 3-storey north block with slate side slopes, a flat deck and twin coped gables at both ends; the big cross gable with a catslide to the SW; the 1½-storey south wing with the bay and a tall SW chimney; the flat-roofed link with a skylight; the lower east extension with the big window; the east wall dormer; three stacks. Deducted: the deck reads as slate, but in Google 3D it is a light-grey flat roof (defect 4). |
| Facades | 4 | Dithridge front against Street View: three pointed 2-lights left of the porch; the gabled porch with the pointed arch, a niche and stepped buttresses; the corbelled oriel; regular 2- and 1-light stone-mullioned windows with label moulds; the string courses. The cross gable's 1-/3-/1-light 2nd floor and slit in the apex match, and so do the chimney with its weathered shoulder and the twin north gables. Deducted: south of the porch the real front has **two** pointed 2-lights, with the oriel over the pier between them, but the model has one (defect 5). The secondary doors have near-round heads where the real ones are pointed (defect 6). |
| Roofs & ground contact | 4 | The roof planes fit the lidar to 0.02 m median. Copings, kneelers, lead ridge rolls and gutters are present. Facade bases are 0.33–0.57 m into grade and massing 1.0–1.4 m, so nothing floats. The only miss is the deck material (defect 4) and a 0.7 m low cell on the link roof (defect 9). |
| Entrances & street | 2 | The main entrance works: sidewalk 10.44 → 0.06 lip → landing 10.67 → 0.17 risers → porch floor 11.35 → oak door at u −296.6, stopping at the leaf. But the battered water table runs straight across the **side door** and the **north door**. Each door leaf starts 0.56–0.75 m above its step behind a stone ledge, so neither door can be reached and both look wrong from the street (defect 1). The same course leaves a 0.12 m stone bar across the porch threshold (defect 2). |
| Model quality | 4 | Budgets pass: 10,962 tris, 7 materials, SHADOW 228 / 3000, COLLIDER 8,405 / 16,000. Glass naming is OK. All 15 massing objects are closed with consistent normals. No degenerate faces. The hole probe finds 0 see-through gaps. The glass is knifed into the walls: no glass face has an outward opaque face behind it within 0.136 m. The only coplanar faces behind glass are inward-facing mullion backs, which are culled. Minor: same-material coplanar strips 0.1–0.2 m wide where massing volumes abut (defect 7), and `MAT_Limestone`'s colour differs slightly from the cathedral's (defect 8). |
| Signs | 4 | `SIGN_1` "108" (12 tris, `MAT_IronBlack`) and `SIGN_2` "St. Paul Cathedral / Rectory / Entrance" (24 tris, oak board on two posts) are flat panels with real text, drawn by the runtime in real fonts. The plaque Street View shows is a bronze one on the **north** porch buttress, and its number looks like "106" (Street View labels the frontage 106 N Dithridge). `SIGN_1` is on the south pier (defect 10). |

## Lidar metrics (re-run, no waiver)

- `roof_residual_median_abs` 0.02, `roof_residual_p95_abs` 0.385, `roof_bias_median` −0.01.
- `iou_lidar_tolerant` 0.7579, `iou_lidar` 0.6698, `iou_osm` 0.7985.
- `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 206.
- `gate_missed` / `targets_missed`: [iou].

My classification of the 206 lidar-only cells (`audit.txt` LIDARONLY / LO lines):

| Count | Class | What it is |
|---|---|---|
| 132 + 2 inside | multi-return (trees) | The garden trees NE and SE of the house, and the Fifth Ave and Dithridge trees. |
| 26 + 2 inside | "solid > 4 m" | Single-return tree crowns, 7–14 m above grade: NE of the north block at u −283..−281 / v 406–419, the garden trees at u −275..−273 / v 403–406, the Fifth Ave trees at u −287..−285 / v 370–371, and the utility pole at about (−302.5, 407.3). The two inside cells, (−280.5, 405.1) and (−279.6, 404.7), are in the unmodelled garden-terrace corner of the OSM outline, under the NE tree crown (a multi-return of 11.3 m at (−279.2, 405.6)). |
| 29 + 5 inside | under 4 m | Hedges and shrubs, 2.5–3.3 m, along Dithridge and the Fifth Ave gable. The inside cells are on the garden terrace (NOTES: shrubs, a railing, a light-well). |
| 4 | over 14 m | Garden tree crowns. |
| 6 | DSM only | |

No building cell is missed, so the waiver holds. The OSM-outline terrace (u −284..−278.3, v 384..405.8) is correctly left
unmodelled. Google 3D shows it as a garden terrace with a square glazed light-well, which belongs in the landscape spec.

## Prioritized defects

### HIGH

**1. The water table runs across the side door and the north door. Both leaves float above a 0.6–0.75 m stone ledge, and the doors cannot be reached.**
- **Where:**
  - **Side door.** `ST_PAUL_CATHEDRAL_RECTORY_FACADE_W`, south-wing west wall, u −294.2, v 377.8..378.8, local (−422.6, 225.9).
    - The leaf (`MAT_DoorOak`) is at z 10.62–12.62 and the step top at 10.62.
    - The water table lies in front of the leaf at u −294.38..−294.22, with its top at **11.18 → 11.32**.
  - **North door.** `ST_PAUL_CATHEDRAL_RECTORY_FACADE_N`, u −288.95..−287.85, v 415.4, local (−432.4, 262.2).
    - The leaf is at z 11.0–13.55 and the step top at 11.0.
    - The water table lies at v 415.54..415.42, with its top at **11.65 → 11.76**.
  - The cause is in `src/facades.py`:
    - `water_table(FW, fsw, *sr("W", 380.3, 376.3))` (line 748) and `water_table(FN, fn, *sr("N", NB["u1"], NB["u0"]))`
      (line 871) each run the full wall length, through the door openings.
    - The courses sit on grade + 0.75 and are 0.18 m deep.
- **Evidence:**
  - `probe_sills.txt`: in front of the side door, the collider top goes step 10.62 → 11.18 / 11.21 / 11.25 / 11.32 → door. In
    front of the north door it goes step 11.0 → 11.65 / 11.68 / 11.72 / 11.76 → door.
  - `probe_doors.txt`: horizontal rays at z 10.75–11.2 (side door) and 11.0–11.5 (north door) hit `MAT_Limestone` 0.12–0.18 m in
    front of the leaf.
  - `side_door.png` and `north_door.png` show it clearly: the oak leaf starts on top of the battered course, and the jambs
    run down past it to the step.
  - Street View from the north (Nov 2024): the north door is a tall pointed opening that reaches the step. Nothing crosses it.
  - Acceptance item 4 (the probe walk to a door) would fail for both doors, because a 0.56–0.76 m rise is well over the 0.35 m
    collider riser limit.
- **Fix:**
  - Split each `water_table` call around the door: side door `sr("W", 380.3, 378.3 + 0.62)` and `sr("W", 378.3 − 0.62, 376.3)`;
    north door `sr("N", NB["u1"], −288.4 − 0.67)` and `sr("N", −288.4 + 0.67, NB["u0"])`, using the outer order of `pdoor`'s
    surround as the gap.
  - Return the course into each reveal, or stop it against the door jambs.
  - Make sure the stone threshold (top = sill: 10.62 and 11.0) fills the reveal from the step to the leaf.
  - Re-run `probe_sills.py`: from each step to its leaf there must be no top above the sill + 0.02.
  - Re-run the walk profiles: max riser ≤ 0.35, ending at the leaf.

### MEDIUM

**2. The porch water table leaves a 0.12 m stone bar across the main-entrance threshold.**
- **Where:**
  - `water_table(FW, fp, *sr("W", PORCH["v1"], PORCH["v0"]))` (line 687) runs across the whole porch front, including the arch
    opening (v 402.75..404.45).
  - At u −299.32..−299.16, v 403.6, local (−437.4, 247.0), its sloped top is 11.33 → **11.47**. That is 0.12 m above the
    11.35 porch floor and 0.29 m above the last tread (11.18).
- **Evidence:**
  - `probe_sills.txt` "main".
  - `porch_close.png` and `porch_in.png`: a pale ledge across the bottom of the arch.
  - Street View: the top step runs into the porch floor with nothing across it.
  - The rise is walkable (≤ 0.35), so the walk still reaches the door. But it is a step up and then down where the real porch is level.
- **Fix:**
  - Split the porch-front water table around the arch (stop it at the arch jambs `pc ± pa`).
  - Let the top tread / porch floor (11.35) run out to the arch face at u −299.15.

**3. (Note for the integrate step, not a model defect.) Entrance probe walk.**
- After defect 1 is fixed, the manifest viewpoints should include one at the main porch, e.g. u −304.5, v 403.6, local about
  (−442.3, 245.0), heading ~66.
- For acceptance item 4, start the probe walk on the sidewalk at u −303, v 403.6 and hold KeyW along +u. The collider profile
  predicts a rise to 11.35 and a stop at u −296.6.

**4. The north block's flat deck is slate. In Google 3D it is a light-grey flat roof.**
- **Where:** `M_NorthBlock`, the four `MAT_SlateBrown` faces at z 23.5 (u −293.85..−286.85, v ≈398..413, about 106 m²).
- **Evidence:**
  - Google 3D top-down and the obliques from S and E show a pale grey flat roof between the slate side slopes, with two small
    vents / hatches on it.
  - In the model, `roof_top_nb.png` and `obl180.png` show a 7 m-wide band of slate there.
  - This is the biggest single roof surface. It is seen from Webster Hall, from Dithridge Towers and from every aerial.
- **Fix:**
  - Assign the flat deck faces (normal z ≈ 1, z 23.5, including the short flats of the twin-gable valleys) to
    `MAT_RoofMembrane`. That material is widely shared across heroes and makes 8 materials, still within the 8-primitive budget.
  - Alternatively, reuse the existing `MAT_RoofMembraneDark` to stay at 7.
  - Keep the sloped planes slate.

**5. The Dithridge front south of the porch has one pointed 2-light window. The real front has two, with the oriel corbelled over the pier between them.**
- **Where:** `FACADE_W` / `WINDOW_DETAIL`, north block west wall between the porch and the link, u −296.6, v 395.8..401.3
  (local x ≈ −431, y 237–242), ground floor and 2nd floor.
- **Evidence:**
  - Street View, Nov 2024, from across Dithridge. Going south from the porch there is a pointed 2-light (with an AC unit),
    then a pier with the corbelled oriel above it, then a second pointed 2-light, then the downpipe and the link.
  - The model (`dith_porch.png`) has the oriel above a single pointed 2-light, and the link starts right after it.
- **Fix:**
  - Put two pointed 2-lights about 1.5 m wide in v 396.3..401.0, at the same sill and head as the three north of the porch.
  - Move the oriel's centre to the pier between them (about v 398.6).
  - Knife the new pane into `M_NorthBlock` as for the others.
  - If the 5.5 m bay can't take two full-size windows, narrow them rather than dropping one.

### LOW

**6. The secondary doors have near-round heads.**
- Both `pdoor` calls rise only 0.52–0.6 m over a 1.0–1.1 m span, so they read as round arches in `side_door.png` / `north_door.png`.
- Street View shows tall pointed (Tudor/Gothic) heads, like the porch arch.
- Fix: raise the apex to about spring + 0.85 × span (equilateral pointed), or use the porch's arch profile.

**7. Same-material coplanar strips where massing volumes abut.**
- The strips:
  - `M_Middle` / `M_CrossGable` west wall, u −296.3, v 390.6..390.7 (0.1 m);
  - `M_CrossGable` / `M_Catslide` west wall, v 383.7..383.9 (0.2 m);
  - `M_Middle` / `M_MiddleRoof` at v 396.0, which is inside `M_NorthBlock` and hidden.
- All are `MAT_Limestone` on `MAT_Limestone`, so they will at most show a faint shimmer of the noise texture.
- Fix: trim `M_Middle` to start at v 390.7 and `M_Catslide` to end at v 383.7, or leave as is.

**8. `MAT_Limestone` colour differs from the cathedral's.**
- Rectory (`src/massing.py` `MATS`): 0.76, 0.72, 0.63. Cathedral glb: 0.74, 0.71, 0.64.
- NOTES says all colours match. The runtime shares materials by name *and* colour, so the two heroes get two limestone
  materials, and the walls differ slightly where the two buildings are seen together.
- Fix: use 0.74, 0.71, 0.64 here, or confirm the difference is on purpose and correct NOTES.

**9. Link roof lidar cell.**
- verify's worst cells are at local (−425, 241) / (−424, 241) → u −290.2, v 393.0: model 17.9, lidar 18.63 / 18.52.
- The cells are next to the glazed hip skylight on `M_Middle`. NOTES says this flat roof falls from 18.5 to 17.9 toward
  the garden, but the model keeps it flat at 17.9.
- Optional fix: slope the west half up to 18.5, or raise the skylight curb. This is within the p95 target either way.

**10. The porch plaque is on the wrong pier, and its number is uncertain.**
- `SIGN_1` "108" is on the south pier face (u −299.15, v 402.38..402.72, z 12.35–12.6).
- Street View shows a bronze plaque on the **north** porch buttress, at about v 404.8..405.3, z ~12.0–12.5. It appears to read
  "106", the address Street View gives this frontage; 108 is the cathedral's.
- Fix: move `SIGN_1` to the north buttress face. Keep "106" only if it can be read clearly, otherwise use a `(...)` note.
  The small number tile on the south pier is not legible, so leave it out or give it a `(...)` note.

## Entrances (collider walk check, `audit.txt` WALK lines, `probe_sills.txt`)

| Door | Sill | Walk result |
|---|---|---|
| Main (oak, at the back of the open porch, u −296.6, v 403.6) | 11.35 | Sidewalk 10.44 → 10.50 (0.06 lip) → landing 10.67 → 10.84 / 11.01 / 11.18 → a 11.47 bar at the arch (defect 2) → porch floor 11.35 → leaf. Max riser 0.17 (0.29 onto the bar). Overhead clearance 2.6 m under the 13.95 porch ceiling. The iron rails are in `RAIL_DETAIL`, outside the collider. |
| Side door (u −294.2, v 378.3) | 10.62 | Lawn walk 10.46 → step 10.62 → **water-table ledge 11.18–11.32** in front of the leaf. Blocked (defect 1). |
| North door (u −288.4, v 415.4) | 11.0 | Lot 10.85 → step 11.0 → **water-table ledge 11.65–11.76** in front of the leaf. Blocked (defect 1). |
| Front walk along Dithridge (u −301.9, v 372..418) | — | Flat on terrain, max dz 0.018. Nothing of the hero projects into the walk. |

## Registration and context

- `public/data/buildings.json` nests `way/104431161#auto0..1` inside the building `way/104431161`, so registering the hero on
  `way/104431161` replaces both. `hideProcedural: []` is right, as NOTES says. Manifest: `"cmu": false`.
- The cathedral (`st_paul_cathedral`, way/104431158) is 22.95 m east at its closest point, so the two heroes meet cleanly
  across the lawn (`ctx_se.png`). They share `MAT_SlateBrown`, `MAT_GlassDark`, `MAT_IronBlack`, `MAT_DoorOak` and
  `MAT_LeadCopper` with identical colours. `MAT_Limestone` is the exception (defect 8).
- The waiver text from NOTES is still accurate: "trees: garden trees NE/SE of the rectory and Fifth Ave trees (crowns 17-30 m)
  plus 2.5-3.5 m hedges; no building cell is missed". Use 206 as the current lidar-only count.

## Fixes after review (export pass)

All changes are scripted in `src/massing.py` and `src/facades.py` (the pre-fix files are kept as
`src/massing_preexport.py.bak` and `src/facades_preexport.py.bak`). Rebuilt with `facades.py`: 67 panes knifed into
21 massing faces, 0 loose, 11,286 triangles. Check renders: `renders/fix/` (dith_porch, porch_close, side_door,
north_door, roof_close_nw).

| # | Defect | Fix |
|---|---|---|
| 1 (high) | Water table across the side and north doors | Each `water_table` call is split around its door and stops at the outer surround order: side door v 380.3..379.04 and 377.56..376.3 (`SD_V/SD_A/SD_O`), north door s 283.9..287.57 and 289.23..296.6 (`ND_U/ND_A/ND_O`). The stone step under each door now spans the full gap and its top is the sill (10.62 / 11.0). `renders/review/probe_sills_after_fix.txt`: side door lawn → 10.62 step → leaf, north door lot → 11.0 step → leaf, with nothing above sill in front of either leaf. |
| 2 (medium) | Water-table bar across the porch threshold | The porch-front course now stops at the arch jambs (`pc ± pa`). Main walk after the fix: walk 10.44 → 11.01 → 11.18 → 11.35 porch floor right at the arch face (u -299.12) → door. Max riser 0.17. |
| 3 (medium) | North-block flat deck in slate | The 23.5 deck faces of `M_NorthBlock` are now `MAT_RoofMembrane` (0.62, 0.61, 0.58), light grey as in Google 3D. The sloped planes stay slate. 8 materials, 8 packed meshes. |
| 4 (medium) | One pointed 2-light south of the porch | Two pointed 2-lights (1.4 m, same sill and head as the three north of the porch) at v 397.45 and 399.95, with a pier at v 398.43..398.97 between them. The oriel is re-centred on the pier (v 397.6..399.8). It now sits on a corbel stack over the pier and a thin corbel table at 14.6-14.75 that clears the arch heads (14.57). |
| 5 (low) | Near-round side and north door heads | Both now rise 0.85 × the span: side door springing 11.9, apex 12.75; north door springing 12.95, apex 13.88. |
| 6 (low) | Plaque on the wrong pier, number unverified | `SIGN_1` is moved to the north pier of the porch front (v 404.85..405.3, z 11.8..12.25, below the impost course). The wording could not be confirmed, so the panel has the note `(bronze plaque on the north porch pier; wording not legible in Street View)` and no number is drawn. |
| 7 (low) | `MAT_Limestone` colour | Set to the cathedral's (0.74, 0.71, 0.64), so the two heroes share one limestone material. |
| 8 (low) | Overlap strips | `M_Middle` now starts at v 390.7 and `M_Catslide` ends at v 383.7. The audit's M_Middle/M_CrossGable and M_CrossGable/M_Catslide wall-strip coplanars are gone (`renders/review/audit_after_fix.txt`). |
| 9 (low, optional) | Link roof 17.9 vs lidar 18.5 | Not changed. It is within the p95 target, and the worst cells are still these three cells beside the skylight. |

Verify after the fixes (`hero/verify.json`, with the tree waiver): `roof_residual_median_abs` 0.02, `p95_abs` 0.385,
bias -0.01, `iou_lidar_tolerant` 0.758 (206 lidar-only cells, all vegetation, as above), `cells_model_only_beyond_1m` 0,
`model_max_z` 26.2 vs DSM 26.21. `gate_missed` is empty. `targets_missed` is the IoU target only, which the waiver explains.

Stats: 11,286 triangles in Blender (11,250 after packing), 8 materials, shadow 228 / 3000, and collider 8,693 / 16,000,
not collapsed. Packed glb `public/models/st_paul_cathedral_rectory.glb`: 395.9 kB, 8 meshes, 8 primitives, `pack.json` ok.
The audit shows all 15 massing volumes closed (nonmanifold 0) and HOLES 0, and the Dithridge walk is flat (max dz 0.018).
