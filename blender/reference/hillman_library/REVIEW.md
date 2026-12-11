# Hillman Library: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts, all in `renders/review/`:
- `audit.py`: object audit, massing closure, buried glass, coplanar scan, and **walk probes**. It builds the export
  collider in memory with `kit/proxies.build_all` (then removes it) and walks a 0.3 m capsule that climbs risers up to
  0.36 m along every entrance approach. Output: `audit.txt`.
- `probe_win.py`: slot-window glass against the pleat faces (checks the coplanar hits).
- `multi.py`: renders (top, 8 obliques, 12 eye-level views).

Every render and both Chrome sessions held a `render-lock.mjs` slot (owner `hillman_library`).

Frame (NOTES.md): TH 18.95°, `x = u cos − v sin`, `y = u sin + v cos`, no offset. u runs ENE along Forbes, v NNW.
Model: `HILLMAN_LIBRARY` in `blender/hillman_library.blend`: 95 mesh objects, 7,302 tris, 8 materials, `SIGN_1` and
`SIGN_2`. It is built by `src/massing.py` and `src/facades.py` (the facades script re-runs the massing).

Evidence:
- `hero.mjs verify hillman_library --accept-iou "<NOTES reason>"` and `hero.mjs stats hillman_library`, both re-run.
  Both are identical to the facade pass.
- Renders in `renders/review/`, with REF hidden except the terrain:
  - `top`, `obl000`–`obl315`;
  - `forbes_front`, `forbes_ne`, `forbes_nw`;
  - `plaza_main`, `plaza_se`, `main_close`, `ne_close`;
  - `ramp_foot`, `ramp_up`, `terrace_doors`;
  - `west`, `south`.
- Google Street View, viewed only (nothing saved or traced):
  - **Sep 2026**, 3960 Forbes heading 165 and 135: head-on to the block and the addition's west end.
  - **Sep 2026**, 3970 Forbes heading 150: the addition's Forbes face.
  - **Sep 2026**, 3945 Forbes heading 185–215: the NE corner and the east face of the addition.
  - **Sep 2026**, 3955 Forbes heading 130: the west end, ramp foot, lettering wall and west stair tower.
  - **Nov 2024**, 221 and 243 Schenley Dr heading 250–290: the east terrace and arcade, and the addition's steel frame.
  - **Jul 2019**, 221 Schenley Dr heading 290: the pre-addition east side.
  - A user photosphere on Schenley Plaza (undated, pre-construction): the old east stair.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof:** residual median 0.05 m, p95 0.64 m, bias −0.03. **Block:** 62.15 × 62.21 m, cornice 25.62, on the lidar edges at TH 18.95°. The terrace levels (5.15–5.58) and the roof furniture (ring 28.65, penthouse 29.95, cores 28.8, units 31.0–31.3) all come from the lidar. |
| Massing: 1968 block | 5 | Square limestone box on a recessed first floor, ringed by terraces. Forbes ramp and west stair tower are as in Street View, and the roof matches the lidar. All massing solids are closed (`MASS` lines in `audit.txt`). |
| Massing: 2025 addition | 3 | **Right:** height, three storeys, footprint and the Forbes-wing west end. Checked in the 3960 Forbes heading-135 pano: the addition's west face projects to u ≈ −769..−771, against the model's −770. **Wrong:** it is three parallel boxes. The real top storey is canted. It cantilevers far beyond L1 at the Forbes / Schenley corner, with a raked white soffit under the prow, and is about flush with L1 at the west end (defect 1). |
| Forbes (north) elevation | 4 | **Matches the Sep 2026 head-on pano:** <br>• 21 pleat modules with paired slot windows in 3 rows <br>• soffit band <br>• recessed first-floor glazing with stone columns <br>• metal terrace rail <br>• podium wall: rusticated base, low ribbon windows, stone panels <br>• the ramp rising west → east, and the lettering wall at its foot <br>**Missing:** the serrated (V-profile) underside of the pleats at the soffit (low). |
| Schenley Plaza (east) elevation | 3 | **Old block:** the pleats and the terrace parapet/rail line are right. **Arcade:** the podium arcade under the east terrace is flat glazing on the massing face. On site it is a deep arcade: dark glazing well behind the columns, under the terrace fascia (Nov 2024 pano; defect 4). **Addition:** the glass reads saturated blue behind a heavy white grid. Real: neutral grey-green reflective glass with thin dark-silver frames (defect 2). The main entrance placement (v 1) is EST and plausible: doors show mid-face on the east G front in the Sep 2026 corner pano. |
| West & south | 3 | **West stair tower:** modelled as solid limestone. Since the renovation it is glass and grey metal panels (Sep 2026, 3955 Forbes; defect 3). This is the "glass element" the facade pass couldn't place. **West podium:** a blank 3–3.6 m concrete wall. On site it has a ribbon of ground-floor windows at grade (defect 7). **South:** no Street View, so plausible only. |
| Roofs | 4 | Lidar-exact ring, penthouse with louvre panels, cores, west roof house and units. Green roof on the addition (EST). The 250 kW PV array is not modelled, and its location was not seen. |
| Ground contact | 5 | **Doors:** every door sill is on its landing or terrace (`DOOR` lines: main 2.14 on DEM 2.14, NE 2.79 on 2.76, Forbes terrace doors 5.55 on the terrace, west door 5.58). **Forbes base course:** stepped every 3 m with the sidewalk (3.69 → 3.23). **Addition dark base:** stepped every 1.5 m. **Buried glass:** only massing glass inside the podium or under grade (`BURIED M_Block_Base`, `M_Add_G`, bottoms 0.87–0.93). This is hidden, not a defect. |
| **Entrances & street connection** | 4 | Every modelled entrance is reachable on the collider (walk probes in `audit.txt`):<br>• **Main** (east, Schenley Plaza): curb u −716.5 → landing at 2.14, max rise 0.09, stops at the glass at u −733.3.<br>• **NE corner doors** (Forbes): sidewalk v 25 → stops at the door at v 19.0, sill 2.79.<br>• **Forbes ramp → terrace doors:** sidewalk (−826, 22) → ramp foot 4.03 → 1:15 ramp → north terrace 5.55 → in under the soffit → stops at the doors at v 8.70. No riser above 0.1.<br>• **Terrace network:** north → NW → west terrace → west stair-tower door; the south and east terraces are walkable (one 0.35 step at the E/E2 split).<br>• **Edges:** the ramp guard (blocks at +1.14), the north rail, the E2 rail (+1.02) and the west parapet stop players falling off terraces.<br>**Open points:** <br>• The landscape hand-off's planter would close the only way onto the ramp (defect 5). <br>• The hand-off still lists an EST east-terrace stair that no longer exists (defect 5). <br>• Small landing lips (defect 8). |
| Model quality | 4 | 7,302 / 60k tris, 8 materials, glass names ok, SHADOW 396 / 3,000, COLLIDER 3,610 / 16,000. No empty material slots and no degenerate faces. The window-on-pleat "coplanar" hits are false positives. `probe_win.py` measures every slot window 20 mm proud of its pleat; the audit's plane test loses about 2 cm to float32 normals at \|x\| ≈ 800 m. **Real z-fights (low):** a 13 m coping strip on `M_StairW`'s roof, and same-material terrace tops (invisible). |
| Signs | 4 | **`SIGN_2`** "HILLMAN LIBRARY" is on the free-standing west end of the ramp wall, where the Sep 2026 pano shows the letters. **`SIGN_1`** "HILLMAN LIBRARY" is on the white L1 band over the main doors. EST: not legible in any pano. Both need a `data/signs.json` style at integrate (defect 9). |

## Lidar metrics

`hero.mjs verify hillman_library --accept-iou "<NOTES reason>"` (re-run; unchanged):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.05 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.64 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | **0.8069** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.8669 | |
| cells lidar-only > 1 m | 634 | explained in NOTES (Posvar deck ~410, Forbes street trees ~100, site walls, 2024 construction kit) |
| cells model-only > 1 m | 796 | target 0 ✘: the 2025 addition (built after the Apr–May 2024 flight), the arcade columns, and the ramp wall's west end |

**The waiver is fair.**
- The 2024-epoch build (`HILLMAN_EPOCH=2024`) gets 0.88 with the same roof fit.
- The rest is outside the OSM outline and isn't Hillman:
  - the raised deck south of the south terrace (z 9–12) sits against Posvar Hall's levels, visible at the left of the
    Nov 2024 Schenley Dr pano;
  - the Forbes street trees are in every Sep 2026 Forbes pano.
- The model-only cells outside the addition are real built things: the lettering wall's free-standing west end is in the
  3955 Forbes pano.
- Nothing in the lidar points to a Hillman bridge to the Posvar deck. Leave it unmodelled.

## Prioritized defects

### HIGH

None. Nothing blocks export: budgets, naming, proxies, sills and every entrance walk pass.

### MEDIUM

**1. The addition's top storey is a parallel box; the real one is a canted prow with a deep corner cantilever.**
- **Where:**
  - `M_Add_L2` in `massing.py` (`A_VN_L2` 21.5, `A_UE_L2` −730.0, rectangular plan).
  - `F_Add_Soffits` (flat at z 10.32) and the `F_Add_L2_*` bands and mullions in `facades.py`.
- **Evidence:**
  - **3970 Forbes, heading 150:** L2 overhangs L1 by several metres at the east end, with a white soffit under it, and
    meets L1 about flush at the west end.
  - **3945 Forbes, heading 185–215:** the prow juts over the corner plaza, its underside raked.
  - **Same pano, the ground floor:** it is set back under L1 at the NE corner, with people standing under the overhang.
  - **The model** shows an even 1.8 m north overhang and 1.5 m east overhang (`forbes_ne.png`, `plaza_main.png`).
- **Fix (EST; keep it to what the panos support):**
  1. Make the L2 plan a quadrilateral. Its north edge runs from (u −770, v 19.9) to (u −730, v ≈ 24). The east edge
     stays at u −730..−729 from v −12 to the new NE corner.
  2. Replace the flat L2 soffit over the cantilever with a raked white soffit:
     - z 10.35 along the L1 face;
     - rising to about 11.0 at the outer edge of the prow.
  3. Rebuild the `L2_N` and `L2_E` bands and mullions on the new edges.
  4. Check that the prow stays above the Forbes sidewalk (v 19.7..26). The L2 underside is ≥ 10.3, so it never blocks a
     player.
- **Checks:**
  - Re-run `facades.py`, then `verify --accept-iou`. Model-only cells rise a little, and the waiver reason still covers it.
  - Then `stats`.

**2. Addition glazing and frames read wrong: saturated blue glass behind a white grid.**
- **Where:**
  - `MAT_GlassBlue`, base colour (0.32, 0.45, 0.55);
  - the `F_Add_*_Mullions` objects: `MAT_WhiteMetal`, 0.07 m wide every 1.5 m, with 0.24 m corner mullions.
- **Evidence:** in all three Sep 2026 Forbes panos the glass is neutral grey-green and reflective, and the frames are
  thin dark-silver lines. White appears only on the soffits and as thin slab-edge lines.
- **Fix:**
  - Set `MAT_GlassBlue` to about (0.30, 0.37, 0.37), roughness 0.1. Keep the name: night lighting keys on "Glass".
  - Move the vertical `F_Add_*_Mullions` to `MAT_MullionDark` at 0.05 m width.
  - Keep `MAT_WhiteMetal` for the soffits, the L2 coping and the slab-edge bands.
  - Thin the L1 sign band to about 0.35 m where it isn't behind `SIGN_1`.
  - The material count stays 8.

**3. The west stair tower is glass and metal panel, not limestone.**
- **Where:** `M_StairW` (u −820.8..−814.7, v −32.9..−19.3, top 24.75, `MAT_Limestone`), and the coping in `F_StairW_Door`.
- **Evidence:**
  - **Sep 2026, 3955 Forbes heading 130:** a full-height glazed shaft on the west face, with grey metal panels and dark
    floor lines, standing out from the stone. Its top is just under the cornice, which agrees with the lidar's 24.75.
  - **The facade pass's open item** ("glass element seen beyond the NW corner, much lower than the cornice") is this
    tower.
- **Fix:** keep the lidar massing. In `facades.py`, clad its W, N and S faces like this:
  - `MAT_Glass` panels 6 cm proud;
  - `MAT_MullionDark` floor bands every 4.5 m (at 10.2 / 14.7 / 19.2) and verticals about every 1.5 m;
  - change the massing wall material to `MAT_Concrete`, so the corners read grey;
  - put the new object in `WINDOW_DETAIL` (`cm_collide = 0`);
  - keep the door at terrace level (still EST).
  - This also removes defect 10a (raise or drop the coping).

**4. The east (Schenley Plaza) podium arcade has no depth.**
- **Where:**
  - `F_Podium_Arcade_E` / `_E2`: columns 0.40 m proud;
  - `F_Podium_ArcadeGlass_E` / `_E2`: glazing on the massing face at u −736.8 / −740.6, z from the DEM to the fascia.
- **Evidence:** Nov 2024 (221 and 243 Schenley Dr) and Jul 2019 show a deep arcade:
  - a heavy terrace fascia;
  - free-standing columns at the face;
  - dark ground-floor glazing set back about 3–4 m.

  The lidar DEM agrees: ground dips to 1.1–1.5 right at the face (`east_terrace` walk: 1.87 → 1.43 at u −734..−740),
  which reads as a walkway under the slab, not a flat wall.
- **Fix:**
  1. Split `M_Podium_E` / `M_Podium_E2` into two parts:
     - a terrace slab: a 1.0 m thick box at the terrace levels, full depth;
     - a ground-floor box set back 3.5 m (to u −740.3 / −744.1).
  2. Move the arcade glazing and mullions onto the set-back face.
  3. Keep the columns at the face, from DEM to the slab underside. They collide.
  4. The arcade floor is the plaza DEM: no slab, so players walk in at grade.
- **Checks:** re-run the east walk probes in `audit.py`. Expect:
  - entry under the slab;
  - glazing stops the walk at the set-back line;
  - no riser > 0.36.

**5. Street hand-off corrections (Forbes ramp approach; the east-terrace stair).**
- **Where:** NOTES.md "Landscape hand-off" and "Entrances" §3, for the landscape spec and the manifest note. No model
  change.
- **a. Ramp foot approach.**
  - **The ramp's only way on is its west end** (u −823.2, v 14.6..18.6, z 4.03): the guard blocks the north side
    (probe `ramp_guard_u821`: blocked at v 18.84). The hand-off planter at u −829..−824.5 × v 14.6..19.8 would leave a
    1.3 m slot.
  - **Fix:** keep u −830..−823.2 × v 14.6..19.7 as level paving flush with the sidewalk (DEM 4.0–4.1). The Sep 2026
    3955 Forbes pano shows people walking straight from the sidewalk onto the ramp past the lettering wall. Put the
    shrubs south of the lettering wall (v < 14.3) or on the terrace, not across the ramp mouth.
- **b. East-terrace stair.**
  - **What the imagery shows:**
    - The only plaza-to-terrace stair (Jul 2019 pano and the Schenley Plaza photosphere) was a wide monumental stair
      with stone cheek walls at the **north end** of the east face. That is where the 2025 addition now stands, so it
      was demolished.
    - Nov 2024 shows a continuous parapet and rail from the addition south.
  - **Fix:** drop the "EST steps v −31..−17" item from the hand-off and from NOTES §3. Nothing should be built there. The
    east terrace is reached from inside and from the north and west terraces.

### LOW

**6. Forbes terrace doors: EST position.**
- **Where:** `F_Forbes_TerraceDoors` (u −777.3..−773.0, v 8.48).
- **Evidence:** in the Sep 2026 panos the first-floor glazing near the addition is behind trees and terrace planters, so
  the doors aren't legible. The 2024 construction sign said "enter at Forbes ramp", so a door on this terrace is right.
- **Fix:** none. Keep the position and say "EST" in the manifest note.
- **Landscape note:** the terrace planters with shrubs at about u −780..−770 (Sep 2026) must leave a ≥ 2 m path from
  the ramp landing (u −800) to the doors.

**7. West podium wall is blank.**
- **Where:** `M_Podium_W` west face (u −823.2) and `M_Parapet_W`, a 3–3.6 m plain concrete wall over grade 2.6–2.9
  (`west.png`).
- **Evidence:** Sep 2026, 3955 Forbes: a ribbon of dark ground-floor windows at grade, like the Forbes podium.
- **Fix:** reuse the Forbes podium-wall code (base course, ribbon at grade +0.62..+1.0, coping) on the west face,
  v −59..14.6.

**8. Landing lips at the addition doors.**
- **Where:**
  - `F_Main_Portal` landing: 1.5 m beyond the L1 line, outer edge at u −730.0, top 2.14 against the plaza at 2.03–2.05;
  - `F_NE_Portal` landing: to v 20.9, 1.2 m into the Forbes sidewalk, top 2.79 against 2.65–2.69.
- **Effect:** walkable (max rise 0.09 in the probes), but they read as small curbs on the plaza and the sidewalk
  (`main_close.png`, `ne_close.png`).
- **Fix:**
  - trim the NE landing to v 19.8, under the L1 overhang;
  - give both landings' outer 0.5 m a sloped top, from the sill down to the DEM;
  - landscape paving takes over beyond that.

**9. Sign styles (integrate step, shared file).**
- `SIGN_2`: metal letters on precast concrete. Suggested style `{"effect":"raised","colour":"#3a3a38"}` (dark bronze).
- `SIGN_1`: on the white L1 band. The runtime default light text won't read on white, so use dark grey/silver
  `{"colour":"#5a5f63","effect":"raised"}`, or move the panel onto the glass band just below as NOTES first described.
- Lanes don't edit `data/signs.json`; list both in the manifest note.

**10. Small surface issues (`audit.txt`).**
- **a. Coping z-fight:** `F_StairW_Door` coping top = `M_StairW` roof at 24.75 (limestone against membrane, a 13 m ×
  0.08 m strip). Fix: coping top 24.76, or fold it into defect 3.
- **b. Same-material hidden overlaps:** terrace tops (`M_Podium_*` with `F_Terrace_UnderSoffit`, 5.50 / 5.55 / 5.58 /
  5.15), the ring corners and the penthouse louvres inside the cores. All are same-material or hidden. No fix.
- **c. Fin-block soffit:** a flat band 9.6–10.4. On site the pleats run into a serrated V-profile underside. Optional:
  drop the pleat faces to 9.6 and make the band's lower edge follow them.

**11. Not modelled (state in the manifest note).**
- the 250 kW PV array (location not seen);
- the glass infill of the Forbes ramp guard (8-material cap; the posts and rails collide);
- terrace planters, street trees, the Pitt totem and bench (landscape);
- the Posvar deck south of the south terrace (Posvar Hall's, not Hillman's).

## Notes for the export lane

- **Fix order:**
  1. Defect 2 (materials only).
  2. Defect 3.
  3. Defect 4.
  4. Defect 1 (the most EST-dependent; keep the cantilever numbers in NOTES with the pano references).
  5. Defects 7, 8 and 10a.

  Re-run `facades.py` (it re-execs the massing), then re-run `renders/review/audit.py`.
- **Walk probes to keep passing:** `main`, `main_s`, `ne`, `ramp`, `west_terrace_from_north`, `terrace_loop_s`,
  `terrace_edge_*`, `ramp_guard_*`.
- **Defect 4 adds new probes:** the arcade entry at grade on the east face.
- **Then:** `verify --accept-iou "<NOTES reason>"`, `stats`, `export`, `pack`.
- **Manifest:**
  - name "Hillman Library", **`cmu: false`** (University of Pittsburgh);
  - sources: USGS 3DEP lidar, OSM, Pitt News, the Dezeen article and the GBBN project page. Google imagery is reference
    only.
  - The note lists the EST items: the addition's cantilever and levels, the main-door position, the Forbes terrace
    doors, the west door.
- **Viewpoints:**
  - Forbes head-on: about (u −785, v 32), looking south;
  - the Forbes / Schenley corner: about (u −718, v 29), looking SW;
  - Schenley Plaza at the main doors: about (u −716, v 1), looking west;
  - the ramp foot: about (u −834, v 23), looking ESE.

  Convert with `x = u·cos18.95° − v·sin18.95°`, `y = u·sin18.95° + v·cos18.95°`.
- **Integrate:**
  - The west end (u −823..−829) is on the 40 m terrain pad west of x −760, so check the probe walk at the ramp foot
    there.
  - Run `tree_hero_clash.py --hero hillman_library`. Forbes street trees stand at v 20–25, in front of the L2 prow if
    defect 1 moves it to v ≈ 24. Shrink `r` rather than remove them.

## Fixes after review (export pass)

Scripts: `src/massing.py` and `src/facades.py` (backups of the reviewed versions: `src/*_preexport.py.bak`). Re-run
`facades.py` (it re-execs the massing and saves). Audit re-run: `renders/review/audit_after_fix.txt` (the audit gained
the east-arcade and diagonal entrance probes). Check renders (workbench, under the render lock):
`renders/export/{forbes_ne,plaza_main,plaza_se,west,main_close,ne_close,obl225}.png`.

| # | Defect | Fix |
|---|---|---|
| 1 | L2 parallel box | **Fixed.** L2 is one closed solid on a canted plan: north edge (u -770, v 19.9) -> (u -729, v 24.0), east edge u -730 -> -729. Flat underside 10.35 on L1, raked cantilever soffit up to 11.0 at the prow tip, white soffit faces 2 cm under it. L2 mullions and the slab-edge band follow the rake; bands and mullions rebuilt on the new edges. EST, as the review said. |
| 2 | Blue glass, white grid | **Fixed.** `MAT_GlassBlue` (0.30, 0.37, 0.37), roughness 0.10 (name kept). Verticals moved to `MAT_MullionDark` at 0.05 m (corners 0.10 m). L1 band 0.35 m, with a 0.52 m backer only behind `SIGN_1`. Still 8 materials. |
| 3 | West stair tower in limestone | **Fixed.** Massing walls `MAT_Concrete`; `F_StairW_Clad_W/N/S` (WINDOW_DETAIL, no collide): glass 6 cm proud, dark floor lines at 10.2 / 14.7 / 19.2, verticals about every 1.5 m, grey panel base at terrace level, grey coping to 24.77. The EST door stays on the W face, now in front of the cladding. |
| 4 | Flat east arcade | **Fixed.** `M_Podium_E/E2` split into `*_Slab` (1.0 m, full depth) and ground-floor boxes set back 3.5 m to u -740.3 / -744.1. Columns (0.7 x 0.7) at the face, under the slab, from the DEM; glazing, mullions, head and sill on the set-back face. Probes: `arcade_e` (v -48.2) and `arcade_e_mid` (v -38) enter at grade and stop at the glazing at u -740.0; `arcade_e2` (v -25) stops at u -743.8; `arcade_along` walks the arcade from v -50 to v -18 at grade with a largest rise of 0.01 m. |
| 5 | Street hand-off | **Done (no model change).** NOTES "Landscape hand-off" and "Entrances" section 3 corrected: the ramp mouth u -830..-823.2 x v 14.6..19.7 stays level paving, there is no east-terrace stair, and the planters keep a 2 m path. Also repeated in the manifest note. |
| 6 | Forbes terrace doors EST | No geometry change; marked EST in the manifest note with the 2 m path rule. |
| 7 | Blank west podium | **Fixed.** `F_Podium_WestWall` (stone base course stepped with the grade, parapet coping) and `F_Podium_WestRibbon` (windows at grade +0.62..+1.0). |
| 8 | Landing lips | **Fixed.** Both landings slope over their outer 0.5 m from the sill to the DEM on the front and both sides; the NE landing ends at v 19.8 under the L1 overhang. Probes: `main` / `main_s` / `main_diag` stop at the doors (feet 2.14-2.15), `ne` / `ne_diag` stop at the NE doors (feet 2.79), no riser above 0.1. |
| 9 | Sign styles | In the manifest note for integrate: `SIGN_1` `{"colour":"#5a5f63","effect":"raised"}`, `SIGN_2` `{"colour":"#3a3a38","effect":"raised"}`. |
| 10a | Stair-tower coping z-fight | **Fixed** with defect 3 (coping top 24.77). |
| 10c | Flat fin-block soffit | Not done (optional): the soffit band stays flat. |
| 11 | Not modelled | Listed in the manifest note. |

Unchanged walk probes all still pass: `ramp` (sidewalk -> ramp foot 4.03 -> 1:15 -> terrace doors at 5.55),
`ramp_guard_*` (blocked by the guard), `west_terrace_from_north`, `terrace_loop_s`, `terrace_edge_*`,
`forbes_sidewalk` (no rise or drop).

After the fixes:
- `verify --accept-iou` (same reason): roof median **0.05**, p95 **0.64**, iou_lidar_tolerant **0.8037**, lidar-only 638,
  model-only 823. The extra model-only cells are the prow, which the waiver covers.
- `stats`: 8,120 tris, 8 materials, shadow 428 / 3,000, collider 4,157 (no collapse).
- `pack --glass-id`: 249.3 kB, 8 meshes / 8 primitives, 8,096 tris, ok.
