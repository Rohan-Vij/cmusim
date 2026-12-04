# Richard King Mellon Hall of Sciences (way/1511149577): independent fidelity review

Reviewer pass 3, 2026-12-03. I reviewed the model only and changed nothing; the .blend was never saved. Every probe and
render ran from scratch scripts (copies in `renders/review/*.py`), and the renders held `render-lock.mjs`
(`construction_1511149577`). Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, n) are frame T from
NOTES.md (origin OSM vertex A, +u NNE along the hollow face, +n WNW). Model: `CONSTRUCTION_1511149577` in
`blender/construction_1511149577.blend` (59 objects, 21,911 tris, 8 materials), built by `src/massing.py` +
`src/facades.py`.

## Identification (confirmed)

OSM's `building=construction` outline is the **Richard King Mellon Hall of Sciences**, Carnegie Mellon University,
4644 Forbes Ave (CMU CDFD page), "at the intersection of Forbes Avenue and South Craig Street", next to the Carnegie
Museums (CMU news, Nov 2023). Neighbours in `ref.json` agree: the Carnegie Museum of Art (solar roof) to the SW, CIC
across Junction Hollow to the E, S Neville St along the E face (centreline about 10 m out from AB). It is CMU's, so the
manifest needs no `"cmu": false`. Name for `hero.mjs manifest --name`: `Richard King Mellon Hall of Sciences`.
Status: steel topped out on 2026-06-08; exterior and interior finishing are under way; it opens in 2027 (CMU news, July 2026).

## Evidence used

- `hero.mjs verify` (with the NOTES waiver) and `hero.mjs stats`, re-run by me: identical to `hero/verify.json` and
  `hero/stats.json`.
- Geometry audit (`renders/review/geom.py`, `copl.py`):
  - a signed-volume check of every closed component: none inverted
  - a precise coplanar-overlap scan of the visible faces (same facing, ≤ 3 cm, triangle clipping)
  - the lowest Z of every object
  - the distance any vertex projects past the OSM outline
- Sim terrain (`public/data/terrain.bin`, the 2024 DEM that the runtime uses) sampled 0.3 m and 4 m outside every face.
- Blender renders (`renders/review/`):
  - WORKBENCH: a top-down, and 8 obliques (heading 0–315° every 45°, tilt 40°, 230 m, target (−192, −114, 14))
  - eye-level views (1.6 m over the DEM): the main entrance, mid-Forbes, the S end of the plaza, the hollow face, the
    loading dock, the museum drive, and the NE end
  - EEVEE views matched to the published renderings: the aerial from above Forbes/Craig, the plaza at dusk, the view
    from across the hollow, and the view from the Forbes bridge
- Published images, viewed only, none saved in the repo (**add them to the manifest `sources`**):
  - CMU CDFD page https://www.cmu.edu/cdfd/buildings/rkm/index.html: `rkm-exterior-corner-view` (aerial over the
    Forbes/Craig corner) and `rkm-forbes-street-view` (from the Forbes bridge, looking W)
  - CMU news, Nov 2023 (unveiling): `rkm-hos-2000-03` (plaza at dusk, from the Forbes/Craig corner looking ESE),
    `-02` (aerial), `-05` (from across Junction Hollow), `-06` (Forbes bridge)
  - CMU news, July 2026 (topping out): the last-beam photo, the only photo of the real structure; it shows the loop's
    steel frame: a tall ground storey, three floors and the setback top storey
- Not available: no Street View or Google 3D of the finished building (NOTES: newest Nov 2024, the pit). I did not
  open a Chrome session. Before the next fix pass, check for a 2025/26 Street View and the OxBlue camera linked from
  the CDFD page, because cladding has been going up since July 2026.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Identification / ownership | 5 | Correct building, owner, address and status (above). |
| Scale & placement | 3 | Plan = OSM outline (square, reads as traced from the site plan). Floor counts match every rendering and the 2026 steel photo: the tower brick is L2–L8 = 7 storeys over the hollow face (r05); the loop is a tall L1 + 3 + a setback storey; the core box rises about 6.5 m over the brick roof (r05: about 6 m). The GSF check (about 31,000 m² against 31,485 published) holds. Heights are floor-count estimates (±3 m). The lidar can't help (2024 pit). The ground floor sits **below** the sim grade at the Craig corner (defect 1). |
| Massing | 4 | Tower slab + loop + glazed setback + green roof + triangular atrium skylight + light-grey core box: all read correctly against the aerial rendering in the matched view (`m_corner_aerial.png`). Misses: the core is a full-height light-grey volume on the W face (defect 5). The aerial shows the setback storey only along the Forbes/NE part, with the SW part a lower green terrace (defect 7). |
| Loop facades (Forbes, plaza, SW) | 2 | The materials and vocabulary are right (Fibonacci UHPC, copper trim, a two-storey gallery window, a recessed colonnade, the setback clerestory with a sunshade). But the treatments are swapped between faces, and the main entrance and the Forbes gallery window are in the wrong places (defect 2). |
| Tower facades | 3 | The tartan brick with paired/single tall windows and copper jambs is close to the renderings. Wrong: the NE end (a curtain wall in r06, defect 4), the glass stair on the S face instead of the E face, the W face under the core (defect 5), and the single brick tone (defect 6). |
| Hollow face & base | 2 | r05 shows a 2-level dark louvre band floating over an open column undercroft with the loading dock. The model has a 6 m louvre band over 17.5 m of concrete with three rows of punched garage windows, which reads as a parking deck. The dock doors are half buried (defect 3). |
| Roofs | 4 | Green roof, skylight notch, gravel ledge, mech block, three stacks, and the core penthouse with a louvre band all match the aerial. The aerial shows more and larger plant units (4 stacks), which is fine at this LOD. |
| Ground contact | 2 | Nothing floats: all massing goes down to −14.53, below the lowest grade at every face (the hollow face grade is −12.6 to −13.4). But: the main entrance doors are 0.3–0.8 m and the W half of the Forbes storefront up to 0.8 m below the sim grade, and terrain pokes through the paving under the cantilever. The loading dock doors are 0.5–1.0 m buried. The S end of the plaza shows a 2.3 m concrete plinth with garage screens toward the plaza (defect 1, defect 3). |
| Model quality (web) | 4 | Budgets ok: 21,911 tris, 8 materials (at the 8-mesh pack limit), glass naming ok, no `SIGN_` (correct: no lettering in any rendering), SHADOW 296 / 3,000, COLLIDER 13,458 / 16,000. No inverted components. No same-plane different-material faces except small ones: door leaves 1 mm off their frames, rooftop louvres 2 cm off their blocks, and copper frames flush with the UHPC (defects 8–11). |

## Lidar metrics

`hero.mjs verify construction_1511149577 --accept-iou "<NOTES reason>"` (re-run 2026-12-03, identical to `hero/verify.json`):

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.0972 | ≥ 0.97 ✘ (gate 0.95 waived) |
| iou_osm | 0.9703 | |
| roof_residual_median_abs | 20.96 m (9 cells) | ≤ 0.15 ✘ (gate 0.3 ✘, **not waivable**: verify exits 2) |
| cells_model_only_beyond_1m | 4,631 | 0 ✘ |
| model_max_z / dsm_max_in_footprint | 47.95 / 9.13 | |

**I endorse the waiver.** The 2024 lidar is the excavation: the DSM is within 2 m of the DEM over 97.5 % of the
footprint, the 9 "roof" cells are crane and ground returns, and the 144 lidar-only cells along AB are the
shoring/retaining edge on the S Neville side. Every target miss follows from the building not existing in 2024.
Nothing in the lidar contradicts the model; it simply can't confirm it. The source order in NOTES ("Which source wins")
is right: plan = OSM, form / floors / materials = the renderings, heights = floor counts. It should go verbatim
into the manifest `note`. That note must also say that `metrics.roofMedian` = 20.96 and `metrics.iou` = 0.097 compare
against the 2024 pit. The kit has no roof-gate waiver, so export/pack/manifest run as separate stages (as NOTES says).

Projection past the outline: skins 0.2 m, fin and band details ≤ 0.66 m, and the dock canopy 2.7 m (out toward S Neville
St, whose kerb is about 6.5 m from AB, so it clears).

## Defects (priority order)

### High

1. **Loop ground floor below the sim grade at the Craig corner: buried doors and terrain through the paving.**
   - Where: Z_FFE 3.0 (M_LoopBase top, M_LoopL1, F_L1Forbes, F_L1W, F_Colonnade). The sim terrain 0.3 m outside the
     face is 2.6–2.9 for Forbes s 0–16 m from C, then 3.4–3.8 from s 20 m to D (x −205…−242, y −80…−86). Along the
     plaza face from D it is 3.8–3.3 for s 0–12, then falls to 0.8 at E.
   - The revolving door and swing doors (F_L1W, about (−237, −95, 3.0)) are 0.3–0.8 m under the grade
     (`e_entrance.png`). So are the W-half Forbes storefront and the restaurant doors (`e_forbes_mid.png`, about
     (−228, −86.5)). Inside the 3 m recess the terrain (3.5–3.8) pokes through the 3.0 paving around the columns.
   - At the S end of the plaza face and on EF (ground 0.8 → −0.3) the 3.0 floor stands on a 2.3–3.3 m concrete plinth
     with garage screens facing the plaza (F_LoopSW_L1, `e_plaza_s.png`). The renderings show people walking straight
     in from the plaza there.
   - Fix (lane):
     - Set the loop ground floor to the sidewalk grade at the Craig corner: Z_FFE ≈ 3.8. Keep Z_L2 = 9.0, so L1 becomes
       5.2 m. Raise M_LoopBase's top and every Z_FFE-based opening, door and column base with it.
     - On the low side, model the grade change as part of the building instead of exposing garage screens: a stepped
       concrete plinth/steps (MAT_Concrete) along the NE third of Forbes (grade 2.3–2.9), and a stepped plaza apron or
       retaining planter along the S half of the plaza face and on EF.
     - Drop the P1 garage holes on DE/EF that only show because of the 2024 pit grade.
   - Fix (integrate step, outside this lane): a terrain patch for the finished plaza (the `meta.terrain.patches`
     mechanism, as for `tepper_west_plaza`): plaza ≈ 3.8 at the corner falling to the museum drive, and the
     construction mound between the NE end and the Forbes bridge (`m_r06_bridge.png`) flattened.

2. **Loop facades swapped between Forbes and the plaza; entrance and gallery window in the wrong places.**
   - Evidence: the aerial `rkm-exterior-corner-view` and the dusk plaza view `rkm-hos-2000-03` (from the Forbes/Craig
     corner, looking ESE; Hamerschlag's cupola is right of the building).
   - Plaza face DE (D → E, 33.5 m): copper-coloured vertical fins at about 1.2–1.5 m pitch over **opaque** light UHPC
     panels, over the full length and L2–L4, plus a large two-storey copper-framed glazed opening on its S half (about
     17–31 m from D). The model (F_LoopW / D_LoopW) has Fibonacci panels with staggered slot windows, fin fields only
     at the corners, and the gallery window 6–15 m from D.
   - Forbes face CD: plain tall UHPC panels with thin copper joints and **no slot windows** near D, a two-storey
     (L2–L3) glazed gallery window about 18–38 m from D, and a vertical-mullion panel stretch toward C. The model
     (F_LoopForbes) has slot windows all along and the gallery window 6–16 m from D.
   - Main entrance: r03 puts the revolving door on the **Forbes** face a few metres E of corner D, under full-height
     glazing that wraps the corner, with horizontal louvre panels to its E and the round-column colonnade further E
     toward C. The model has it on the plaza face near D.
   - SW/S faces (F_LoopSW, F_LoopS): the model has 0.6 m copper fins over glass L1–L4. The aerial shows these faces
     mostly as copper-striped UHPC like DE, glazed at L1. Keep the fins, put opaque UHPC behind them above L2, and keep
     glass at L1.
   - Fix: in `facades.py` loop_upper calls, give DE the fin-field treatment with UHPC backing and the big window at
     s 17–31. Give CD plain Fibonacci panels (no or very few slots) with the gallery window at s 18–38 from D
     (L2–L3). Move the revolving door group to CD at about 3–9 m from D, and keep full-height storefront glass round
     corner D.

3. **Hollow face below L2 reads as a parking deck; dock doors buried.**
   - Evidence: `rkm-hos-2000-05`. Under the 7 brick storeys there is a **dark grey louvre band about 15 m tall** (L1
     plus the two garage levels behind it). It sits over an **open undercroft with round/square columns** at the drive
     level, where the loading dock and trucks sit under the building. Only the S end (under the glass stair) has a
     light concrete wall to the ground.
   - The model (F_TowerE / D_TowerE, also F_TowerNE) has the louvre band only 3.0–9.0. Below it is 17.5 m of concrete
     (Z_BASE −14.53 to 3.0) with three rows of punched garage openings (−12.6…−9.4, −6.9…−3.7, −1.4…1.8; about 30
     holes) and three roll-up doors at u 44–60 from −13.9 (`m_r05_hollow.png`, `e_hollow`).
   - The sim grade at the face is −12.7…−13.4, so the dock doors (bottom −13.9) are buried 0.5–1.0 m
     (`e_dock.png`, about (−152, −112)).
   - Fix:
     - Run `louvre_screen` on AB and BC from about −6.0 to Z_L2 9.0, and drop the P1/P2 punched holes behind it.
     - Make the drive level (grade to −6.0) an open colonnade: 0.8 m columns on the ~6.4 m structural bays at
       OFF + 0, with the recessed back wall about 4 m in, in MAT_Concrete/MAT_MullionDark. Put the three dock doors
       on that back wall, with sills at the local grade + 0.05 (≈ −12.6).
     - Keep the solid concrete only at the S end (u 0–6), under the glass stair.
     - Keep the collider closed at the outer line if walking into the undercroft is not wanted.

### Medium

4. **Tower NE end (F_TowerNE, face u = 64.58, n 0–24) should be largely a glass curtain wall.**
   - Evidence: the Forbes-bridge rendering (`rkm-forbes-street-view` / `rkm-hos-2000-06`) shows the tower's NE end
     above the loop as a full-height, copper-framed glass curtain wall (transoms per floor, copper side frames). The
     brick beside it is a large-scale tartan of light/dark brick bands with copper vertical strips and few windows.
     The aerial confirms a nearly blind brick NE edge on the hollow side.
   - The model has the same windowed tartan (4 bays × 7 floors) over the whole NE end (`m_r06_bridge.png`).
   - Fix: over n ≈ 10–24, from L2 (or at least from the loop roof 22.8) to Z_PAR, a MAT_GlassLight curtain wall with
     1.5 m mullions, floor transoms and 0.4 m MAT_CopperTrim side frames. Make the n 0–10 brick blind tartan (string
     courses and piers only, plus one copper strip). This is the view walking in from campus over the Forbes bridge.

5. **S end of the tower: the glass stair is on the wrong face, and the W face under the core is brick instead of light-grey panel.**
   - Evidence: `rkm-hos-2000-05` shows the full-height copper-framed glass stair on the **E (hollow) face** at its
     S end, between the light-grey S face and the brick, from the louvre-band top to the roof. The aerial shows the
     light-grey core volume running **full height on the W face** at the S end (from the green roof up to the
     penthouse top), with a copper-framed glass strip at the SW corner.
   - The model has the stair on the S face (F_TowerS, n 0.4–3.9). Brick tartan runs under the core box on the E face
     (`tartan(w, …, 0.0, U_CORE, 2, …)` in F_TowerE, u 0–16) and on the W face (F_TowerW, s S_CORE…L, i.e. u 0–16,
     floors L6–L8). The white panel appears only above the roof.
   - Fix:
     - E face: the glass stair at u ≈ 0.5–5.5 from Z_L2 to Z_TOWER, with copper edge fins; tartan from u 5.5.
     - S face: the light-grey panel field across the full width (remove the stair hole).
     - W face u 0–16: the WHITE panel field from the setback roof (27.4) to Z_CORE, with a copper-framed glass strip at
       u ≈ 0.5–4.5, flush with the penthouse skin above, so the light-grey volume reads as one piece from the green
       roof to the top as in the aerial.

6. **Tartan reads as plain dark brick with windows.** The renderings' tartan comes from **two brick tones**: r05 shows
   a mid-grey speckled field with darker grey horizontal bands at the floor lines and darker vertical piers, plus
   0.6 m-wide slot windows about one floor tall, staggered with copper jambs. In the model the piers and string
   courses (D_TowerE / D_TowerNE / D_TowerW) use the same MAT_DarkBrick (0.20 linear) as the field, so the plaid
   disappears beyond 30 m (`obl_sheet.png`). Fix within the 8-material budget: lighten MAT_DarkBrick to about 0.28–0.30
   linear (mid-grey, as r05) and put the piers and string courses in MAT_MullionDark (0.15). Narrowing the windows to
   about 0.6 × 3.6 m slots would match the renderings better but is optional.

7. **The setback storey is uniform all round; the aerial shows it only on the Forbes/NE side.** The aerial shows the
   glazed setback storey with its sloped sunshade along Forbes and the NE end. On the plaza/SW/S side the green roof
   steps down to the loop roof (22.8) as a lower planted terrace with stairs. The model (M_Setback, F_Setback) runs the
   setback storey round all five faces with a 3–4 m gravel ledge. Fix (low confidence, renderings only): end M_Setback
   about 4 m short of the DE face and the SW/S faces, put MAT_GreenRoof on the loop roof there, and add the stair from
   the terrace up to the upper green roof. If this changes the massing, re-run the shadow proxy.

### Low

8. **Door leaves 1 mm in front of their frame panels.**
   - Where: F_L1Forbes and F_L1W `rw(…, GW + 0.121, GLASS_D)` against the `box(…, GW, GW + 0.12, …)` frame
     (about 17 m², at (−228.1, −86.5, 3.8) and (−237.0, −95.2, 3.9)).
   - Effect: the door leaves z-fight beyond about 40 m, i.e. across the plaza.
   - Fix: put the leaf at GW + 0.16 (in front of the frame box), or remove the frame box's front face behind the leaf.
9. **Rooftop louvre faces 2–3 cm off their blocks.**
   - Where: R_TowerRoof (MAT_MullionDark) on M_Mech (MAT_WhitePanel), gap 0.02, 210 m² at (−160.7, −126.9, 42.4).
     F_Penthouse louvre band (MAT_MullionDark) on F_Penthouse / M_Core (MAT_WhitePanel), gap 0.03, 141 m² at z 43.4.
   - Effect: they flicker at the LOD0 range (180–300 m) in aerial views.
   - Fix: offset them by 0.08 m.
10. **Glass 3 cm in front of the massing in every opening.**
    - Where: F_TowerE 651 m², F_Setback 532, F_L1Forbes 309, F_LoopS 299, F_LoopSW 277, F_LoopForbes 273, F_TowerNE
      242, F_LoopW 202, F_TowerW 201, F_L1W 185, F_TowerS 133, …
    - Effect: depth-safe to about 225 m with near 0.1 m. That is inside LOD1 on low/medium/high (120/180/250 m), but
      marginal on ultra (300 m).
    - Fix (cheap): GW 0.06–0.10.
11. **Copper frame faces flush with the UHPC skin at the corner-D gallery windows.**
    - Where: F_LoopForbes / F_LoopW MAT_Concrete against MAT_CopperTrim, gap 0.0, about 5.6 m², at (−236.4, −85.2, 11.2),
      (−238.6, −101.0, 12.9) and (−240.9, −92.3, 15.8).
    - Fix: bring the copper frame 0.03 m proud. This goes away if defect 2 moves the window.
12. **Manifest (lane, at the manifest stage).**
    - `--name "Richard King Mellon Hall of Sciences"`, CMU's (no `cmu`).
    - `sources`: the CMU news Nov 2023 and July 2026 stories, the CDFD page, the Archinect article,
      cmu.edu/hall-of-sciences.
    - `note`: the "Which source wins" paragraph from NOTES, plus the roof-gate caveat (defect discussion above).
    - `viewpoints`: at least plaza-corner (−266, −78, heading 115), forbes-bridge (−110, −61, heading 255) and
      neville-hollow (−140, −135, heading 300).
    - Nothing in `hideProcedural`: no other OSM building overlaps the outline.

## What is good and should stay

- The identification, and the source order spelled out in NOTES.
- The plan, the floor counts, the core box height, the green roof with the atrium skylight, and the setback clerestory
  with its sunshade.
- The colonnade and the ground-floor recess on Forbes; the copper-and-UHPC vocabulary; the tartan rhythm.
- The method: skins 0.2 m proud with closed ends, details out of the collider. It is clean: no inverted components,
  no visible same-plane overlaps beyond defects 8–11.
- No invented lettering.

## Fixes after review (pass 4, 2026-12-03)

All fixes are scripted in `src/massing.py` + `src/facades.py` (pre-review copies kept as `src/*_prereview.py.bak`);
`facades.py` re-execs the massing, rebuilds every child collection, box-projects UVs (1 unit = 1 m) on all 62 meshes,
runs the lidar check and saves. Re-run from scratch after the pause; check renders (same cameras as the review) are in
`renders/fix/`.

| # | Fix |
|---|---|
| 1 | Z_FFE 3.0 → 3.8 (S Craig corner sidewalk grade), L2 kept at 9.0 (L1 5.2 m). `F_GradeApron`: walkable stairs (risers ≤ 0.17) where the grade drops ≤ 1.7 m, planted concrete tiers below that, along Forbes, the plaza face and EF (99 treads). Garage screens toward the plaza (EF) dropped; only the S face toward the museum drive keeps them. Entrance doors and storefront now sit on the grade (`e_entrance`, `e_plaza_s`). The terrain patch for the finished plaza and the mound by the Forbes bridge is still an integrate-step item. |
| 2 | Plaza face DE: copper fins at 1.35 m over opaque UHPC, L2-L4, with the big copper-framed window at s 17-31 from D. Forbes CD: plain tall panels with thin copper joints near D, gallery window 18-38 m from D (L2-L3), slot-window stretch only toward C. Main entrance (revolving door between swing doors) moved to Forbes 3-9 m from D; restaurant door pairs at s 33 / 40. SW and S faces: fins over UHPC above L2, glass kept at L1. |
| 3 | Hollow face: louvre band −6.0 … 9.0 over an open drive-level undercroft (u 6 → NE end, 4 m deep): 9 square 0.8 m columns, transfer fascia, drive slab at −12.6, back wall with three roll-up dock doors (sills −12.55) and two service doors. Solid concrete only at u 0-6. Massing split into `M_TowerUpper` (from −6.0) + `M_TowerPodium` (notched), so the collider and shadow follow the undercroft. |
| 4 | Tower NE end: copper-framed glass curtain wall over n 10-23.6 from L2 to the parapet, 1.5 m mullions, floor transoms; n 0-10 blind two-tone tartan with one copper strip. |
| 5 | Glass stair moved to the E face at u 0.5-5.5 (L2 → roof, copper edge fins); S face is a full-width light-grey panel field; W face under the core (u 0-16) is the light-grey panel from the loop roof to the core top with a copper-framed glass strip at the SW corner. |
| 6 | MAT_DarkBrick lightened to 0.29 linear (mid-grey); piers and floor bands in MAT_MullionDark; tower windows narrowed to ~0.7 × 3.4 m slots. |
| 7 | Setback storey pulled back 8 m from DE, EF and S (kept 4 m on Forbes / NE); `R_Terrace`: 0.3 m green terrace on the loop roof on those sides with a 29-riser stair (0.173) up to the upper green roof. Shadow proxy rebuilt from the new massing. |
| 8 | Door leaves at GW + 0.16, in front of their frame boxes (`door()` helper). |
| 9 | Rooftop and penthouse louvres 0.08 m off their blocks. |
| 10 | GW 0.03 → 0.08 (glass 0.12 m behind the skin face). |
| 11 | Copper gallery-window frames run 0.03 m into the opening, so no face shares a plane with the UHPC reveals. |
| 12 | Manifest: name, sources, note, viewpoints and empty `hideProcedural` as listed (manifest stage). |

Result: 17,285 visual tris, 62 meshes, 8 materials; SHADOW 316 / 3,000, COLLIDER 11,125 / 16,000; `hero.mjs stats` ok.
Verify (IoU waived, reason as before): iou_lidar_tolerant 0.089, iou_osm 0.9705, roof_residual_median_abs 16.66 (9
cells, 2024 ground / crane returns), cells_model_only_beyond_1m 4,672, model_max_z 47.95. The roof gate cannot be waived
by the kit, so verify exits 2 and export / pack / manifest run as separate stages, as agreed above.

Left as is: under the undercroft and at the dock the 2024 DEM (spoil and pit edge) still rises over the −12.6 drive
slab in places (`renders/fix/e_dock.png`); that is the sim terrain, not the model, and goes with the terrain patch.
