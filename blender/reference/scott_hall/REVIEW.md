# Scott Hall: independent fidelity review

Reviewer pass 3, 2026-12-02. I did not build this model and changed nothing in it. I opened
`blender/scott_hall.blend` (saved 02:08 by `src/facades.py`) read-only in background Blender and never saved it.
Every probe and render ran from scratch scripts outside the repo, and verify/stats wrote their JSON to scratch, so
`hero/*.json` is unchanged. No other Blender process had the file open (the only running Blender was another
worktree's `tepper.blend` export). Frame: X = east, Y = north, Z = NAVD88 − 272 m. Building grid G as in NOTES.md
(TH = −15.5°, `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`). All coordinates below are G (u, v) unless
marked world.

## State of the model

The lane was marked RESUMED, but both passes are finished. `NOTES.md` exists (written 02:32) and covers massing
and facades. `SCOTT_HALL` holds `_MASSING` (23 volumes, 300 tris), `_FACADE_NORTH/_WEST/_SOUTH/_UNDERCROFT` and
`_MULLION_DETAIL`: 95 meshes, 7,936 tris. Every massing volume is closed and has positive volume. Facade meshes are
open single-sided quads built with explicit outward normals (`MB.face`).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.03 m, p95 0.20 m, bias −0.01, 0 model-only cells. Model max 33.40 against DSM max 33.82 (a pole or tree at u −17, v −268). Walls sit on the lidar returns: W −68.05, N −227.85, tower N −227.35, bump-out −16.3. The west-bay step at u −61.1 matches the lidar break at −61.25..−61.1. |
| Massing | 4 | The box, lower west bay, brick tower, east block with bump-out, base, yard enclosures, rooftop screens, equipment, penthouse, stacks, walkway deck (13.85, lidar 13.80–13.92) and pavilion (folded roof 18.4/19.4, lidar 18.46–18.48 / 19.23–19.24) all fit. The west-bay **parapet is 0.75 m too tall**, which hides the roof step (defect 1). `M_CanopyN` extends 7 m too far west (defect 5). |
| North (Hamerschlag Dr) | 4 | Street View (Sep 2023) shows grey brick with white dash bars, the metal-panel enclosure with a door and rail on its roof, and white sloped columns under the cantilever. All of these are in the model. There is no canopy over the base door (defect 5). |
| West (Junction Hollow / S Neville St) | 4 | Street View (Mar 2025) shows a light pixel-pattern curtain wall with darker vision panes, a continuous top-storey vision strip on the south half, and a fan of white sloped columns over the brick base. The model has all of these. The parapet height is wrong (defect 1). |
| South (Mall plaza) | 3 | The bands, clear panes, entrance against Wean and the sign wording (confirmed) are right. Tinted fins cover only the west 62 % of the west run, but Street View shows them along the whole wall up to the entrance (defect 2). The sign is beside the door, not over it (defect 7). There is a spurious rail between the walkway and the plaza (defect 8). |
| Roofs | 3 | The main roof equipment layout matches the lidar (EquipCW/S p50 27.73–27.76, tower stacks p90 33.3). The west-bay roofline is wrong (defect 1). Rooftop copings z-fight with the box tops (defect 9). |
| Bertucci pavilion | 3 | The plan and roof fit the lidar. The door is in the wrong place and sunk 0.4 m (defect 3). The "…BERTUCCI NANOTECHNOLOGY LABORATORY" lettering is missing (defect 4). The glass roof overhang is modelled as flush metal (defect 13). |
| Ground contact | 4 | All volumes reach below the DEM. Main entrance sill 13.76 against DEM 13.76–13.77. Base doors sit on the enclosure roof (−8.1) and the yard. Column feet are at DEM − 0.3. Exceptions: the pavilion door (defect 3) and the canopy (defect 5). |
| Model quality (web) | 4 | 7,936 visual tris (budget 60k). 19 materials, which is in line with other heroes (13–21 calls). Glass naming is clean. `SIGN_1` is 12 tris with `text` and faces outward (SSW). Shadow proxy 300 tris, collider 1,048. There are minor coplanar faces (defect 9). |

## Lidar metrics

I re-ran `hero.py verify` and `stats` (scratch JSON). Both are identical to `hero/verify.json` / `hero/stats.json`:

| Metric | Value | Target / gate |
|---|---|---|
| roof_residual_median_abs | 0.03 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.20 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | **0.8861** | ≥ 0.97 ✘, gate 0.95 ✘: **needs the waiver** |
| iou_lidar / iou_osm | 0.8016 / 0.8732 | |
| cells lidar-only / model-only > 1 m | 272 / 0 | model-only 0 ✔ |
| model_max_z / dsm_max | 33.40 / 33.82 | |

**IoU waiver: I endorse it.** I spot-checked the verify lidar-only samples against the neighbour outlines in
`ref.json`:
- world (−110, −268) = G (−34.4, −287.6) is Hamerschlag Hall's east wall.
- (−81, −241) = G (−13.6, −253.8) is inside Wean Hall (u > −19.8).
- (−84, −207) = G (−25.6, −221.9) is the tree north of the tower, which is visible in Street View.
- (−141, −230) = G (−74.4, −247) is the Junction Hollow tree line west of the box.

None of these is missing Scott Hall structure.

Worst roof cells are all 1-cell smears:
- On the 22.25 / 23.0 step line (world (−127, −229) … (−121, −207) = u ≈ −61.2): DSM 22.8–22.97 against the model
  22.25. The lidar points on each side of the step are 22.20–22.25 and 22.97–23.01.
- At the tower west edge (world (−96, −235), (−102, −234)).

`hero.py stats`: ok (numbers as in the scorecard).

## Defects (priority order)

No high-severity defects. The model is ready for export once the mediums are fixed or consciously deferred.

### Medium

1. **West-bay parapet 0.75 m too high, so the roof step disappears.**
   - The north, west and south curtain walls run to `Z_ROOF` 23.0 with coping to 23.12 along the whole west bay.
     A `MAT_MetalPanel` "parapet back" (`rect_w(..., Z_ROOF_W, Z_ROOF, -D-0.01, -1)`) closes them. Affected:
     - `F_N_Box_cw` over u −68.05..−61.1
     - `F_W_Box_cw` over its whole length, v −227.85..−256.08
     - `F_S1_Box_cw` over u −68.05..−61.1
   - The lidar along that perimeter is p50 22.27–22.40 and max 22.50 (north edge strip v −228.6..−227.6, west edge
     strip u −68.4..−67.6, south edge). The main-box edges read 23.04–23.15 against a 23.00 roof, so the real
     parapets are only ~0.1–0.15 m.
   - In the obliques and the S Neville St view, the west bay therefore looks the same height as the box, and the
     visible step at u −61.1 is lost.
   - Fix in `facades.py`:
     - Over the west bay, end the curtain/coping at `Z_ROOF_W` + 0.15 ≈ 22.40 (N: u `lwb`..L, W: all of it,
       S1: 0..`lws`) and drop the three parapet-back panels.
     - Give the exposed 0.75 m step face of `M_Box` at u −61.1 (now bare `MAT_CurtainGlass` massing between 22.25
       and 23.0) a coping and metal-panel or curtain-wall finish.
2. **South fins far too sparse.**
   - The fin loop in `facades.py` stops at `wS1.L * 0.62`, so fins cover only u −68..−46. The east run `F_S2` gets
     just two green fins.
   - Street View from the Mall plaza (Nov 2017, pano at world ≈ (−92.7, −259.3), headings 20 / 310) shows tinted
     blue, green and amber glass fins staggered along the **entire** south wall: the east 38 % of the west run and the
     two-storey lobby right up to the entrance. They are set at an angle to the wall.
   - Fix: run the fin loop over `0..wS1.L`, and add the same staggered fins on `wS2` from Z_PLAZA + 0.2 upward,
     stopping 1 m short of the door. Optionally rotate each fin about 30° in plan.
   - Keep the `*SpandrelGlass*` names.
3. **Pavilion door misplaced and sunk 0.4 m.**
   - `F_Pav_N_mullions` puts the door at the middle of the N face, u ≈ −24.4..−22.6 (`m0 = w.L/2 − 0.9`), with its
     sill at Z_PLAZA 13.76.
   - The DEM there is 14.16–14.23, so the bottom 0.4 m of the door is underground.
   - Street View (same pano, heading 215) shows the double glass door on the N face toward the plaza, near the east
     end, u ≈ −21.3 (±1.5 m). There the DEM is 13.76–13.81.
   - Fix: centre the door at u ≈ −21.3. Set the sill to the local DEM (`gz` at the door, about 13.78). Keep the
     door-head band at sill + 2.9.
4. **Missing pavilion sign.**
   - Street View shows large lettering on the glass fascia above the pavilion door: "…JOHN BERTUCCI / NANOTECHNOLOGY /
     LABORATORY". The first words are cropped. NOTES gives the lab's name as "Claire & John Bertucci Nanotechnology
     Laboratory".
   - Fix: add `SIGN_2`, a ≤ 48-tri box on the N fascia above the door (z ≈ 16.8–17.9, u ≈ −23..−19.5), with
     `text` = "CLAIRE & JOHN BERTUCCI\nNANOTECHNOLOGY\nLABORATORY". Confirm the first line in a closer pano. If it
     can't be read, drop the unconfirmed words.
5. **`M_CanopyN` in the wrong place and too low at its east end.**
   - The model canopy covers u −45.3..−30.7, v −228.27..−225.0, z −5.6..−5.25.
   - The lidar has a flat return at −5.3 only over **u −38..−30.7** (v −228..−225.5). Over u −46..−38 it reads
     −7.0..−9.0 (enclosure roof and yard).
   - Street View (Hamerschlag Dr, Sep 2023) shows **no canopy** above the base door (u −42.3..−40.9) or its rail.
     The metal canopy on posts stands west of enclosure E, under the cantilever.
   - Over u −33.8..−30.7, east of the enclosure, the canopy is only 0.8–1.4 m above DEM −6.6..−6.8. It is in
     `SCOTT_HALL_MASSING`, so it is also in the collider and blocks walkers at chest height.
   - Fix in `massing.py`:
     - Trim it to u −38.5..−30.7.
     - The −5.3 object 1.4 m above grade reads as an equipment pad, landing or unit rather than a canopy. Make it a
       solid box from grade to −5.3, or confirm it in imagery.
     - Optionally add the real yard canopy on posts at u ≈ −58..−47, under the soffit, as detail. The lidar cannot
       see it there.
6. **Export must carry the IoU waiver.** A plain `hero.mjs verify scott_hall` fails the gate (reproduced: `ok: false`,
   "iou_lidar_tolerant 0.8861 (>= 0.95)").
   - Fix: run `node scripts/hero.mjs verify scott_hall --accept-iou "neighbor buildings (Wean, Hamerschlag, FMS) and
     trees inside the 6 m buffer; all Scott Hall structure is modeled"` before `manifest`.
   - Run `manifest` with `--hide way/1444791398,relation/19755654`. Both are separate procedural "Scott Hall" entries
     over the same footprint in `public/data/buildings.json`. I confirmed both ids are present there.

### Low

7. **`SIGN_1` position.**
   - The wording "SHERMAN AND JOYCE BOWIE / SCOTT HALL" is confirmed by Street View.
   - On site the lettering sits on the dark band **directly over the entrance**, from about 1 m left of the door to
     its right jamb. The model panel is at u −24.6..−21.0, entirely left of the door (u −20.9..−19.1).
   - At z 16.62–17.32, its lower-right corner also sits behind the door hood (`F_S2_cw`, u −21.5..−19.05,
     z 16.71–16.86, 0.55 m deep).
   - Fix: u ≈ −22.2..−19.2, z ≈ 16.95–17.5, above the hood.
8. **Spurious east rail on the walkway.**
   - `F_Bridge_E_rail` runs at u −30.7, v −274.5..−261.9, but the ground just east of it is already the plaza: DEM
     13.7–13.8 at u ≥ −30, level with the 13.85 deck.
   - Street View shows the plaza continuous with the walkway, with a rail only on the light-well (west) side.
   - Fix: remove the east rail and keep the west one.
   - Note: the rails are `cm_collide = 0`, so the deck's west edge over the ~10 m drop (DEM 2.9–6 at v −270..−274)
     has no collider. Consider a thin collidable rail box.
9. **Coplanar faces (z-fight).**
   - Every rooftop coping (`F_M_Screen*_trim`, `F_M_Equip*_trim`, `F_M_Penthouse_*_trim`) has its top face at
     exactly the box top. That puts `MAT_MullionSilver` on `MAT_RoofMembrane`, 0.2–1.25 m² per pair, e.g.
     `F_M_ScreenN_0/2_trim` × `M_ScreenN` at z 25.45. This flickers in aerial and fly views.
   - Also: the white jamb panel's end face against the last S2 mullion at u −18.8 (`F_S2_cw` × `F_S2_mullions`,
     0.85 m²).
   - Fix: lift each coping top 2–3 cm above `ztop`, and stop the jamb 1 cm short.
10. **Hidden geometry.**
    - `F_S2_cw` glass and bands run from z 0.0, but the DEM in front is 13.4–13.8 everywhere except the walkway gap
      (u −33..−31). About 100 tris are underground.
    - Coincident massing bottoms: `M_EquipC`/`CW`/`S`/`E`, `M_Screen*` at 22.95, and `M_Box`/`M_BoxWest` soffit at
      4.0. These are harmless.
    - Fix: start S2 glass at the plaza except over u −33.2..−30.6, if tris are needed.
11. **East faces toward Wean are unverified.**
    - `E_Bump` (u −16.3, v −254..−232.7), `E_East`, `S_Bump` and `N_East` carry accent bars only, with no openings
      and no link to Wean.
    - Not visible in imagery reachable this pass. Check them in a pano from the Wean side.
12. **Object naming.** `F__world_columns` (double underscore from the `IDENT` wall "_world"). Rename it
    `F_Undercroft_columns`.
13. **Pavilion roof edge.**
    - Street View shows a steel-framed glass roof edge projecting about 1–1.5 m beyond the N wall over the door. The
      model's fascia is a flush `MAT_MetalPanel` strip.
    - Fix: add a thin glazed overhang (a `*Glass*` name, `cm_collide = 0`) on the N side at the roof line.
14. **NOTES wording.** NOTES calls `M_Bridge` a "covered walkway". The lidar shows an open deck (13.76–13.92, nothing
    above it until the box at 23), and the model is correct. Fix the note.

## What I checked, and how

- **Renders** (scratch only, under the render lock):
  - WORKBENCH top-down plus 8 obliques at 45° steps (130 m out, 85 m up).
  - EEVEE eye level at NOTES' spots (Hamerschlag Dr h200, S Neville St h120, Mall plaza h20 / h330) and at the
    plaza entry, pavilion, undercroft and Wean gap.
  - No gaps, flipped normals or floating parts are visible.
  - The columns fan correctly in the Neville view.
- **Google 3D.** I tried it in Chrome under the lock. Tiles rendered, but URL-driven obliques over Scott Hall
  did not frame reliably, so massing was judged on the lidar and the renders. Street View panos (S Neville St Mar
  2025, Hamerschlag Dr Sep 2023, Mall plaza Nov 2017) were checked for facades, the sign and the pavilion. Imagery
  was used as reference only and nothing was saved.
- **Ground contact.** The DEM was sampled under every massing volume and along every facade line, 1.5 m and 4 m out.
- **Coplanar faces.** Searched across all objects with exact polygon overlap.

## Fixes after review (export pass)

All fixes are scripted in `src/massing.py` / `src/facades.py` and re-runnable (`facades.py` re-execs the massing).
UVs are box-projected (1 unit = 1 m) on every mesh by `box_uvs()`.

| defect | fix |
|---|---|
| west-bay parapet 0.75 m too high (medium) | curtain wall + coping over the west bay now end at `Z_WP` = 22.40 (N wall u lwb..L, whole W wall, S1 0..lws); the three parapet-back panels are gone; the exposed step face of M_Box at u -61.1 (z 22.25-23.0) has a MAT_MetalPanel cladding and a coping (`F_WBay_Step_panel`, ROOFS) |
| south fins too sparse (medium) | fin loop runs over the whole S1 run (0..L) for every storey, and staggered fins on S2 from the plaza up stop 1 m short of the door / sign; every fin is turned 30 deg in plan (`fin()`); *SpandrelGlassFin* names kept |
| pavilion door misplaced / 0.4 m underground (medium) | door centred at u -21.3 near the east end of the N face, sill on the local DEM (13.77), door-head band at sill + 2.9 |
| Bertucci lettering missing (medium) | `SIGN_2` (12-tri box) on the glass above the door canopy, text `CLAIRE AND JOHN BERTUCCI\nNANOTECHNOLOGY\nLABORATORY`; first line confirmed in a closer Street View pano (Mall, Nov 2017), which reads "AND", not "&" |
| M_CanopyN misplaced (medium) | replaced by `M_PadN`, u -38.5..-30.7, a solid MAT_MetalPanel pad / landing from grade to -5.3 (no chest-height slab in the collider any more); optional yard canopy on posts not added (height unverified) |
| export waiver + hideProcedural (medium) | verify run with `--accept-iou "neighbor buildings (Wean, Hamerschlag, FMS) and trees inside the 6 m buffer; all Scott Hall structure is modeled"`; manifest hides way/1444791398 and relation/19755654 |
| SIGN_1 position (low) | moved directly over the entrance, u -22.2..-19.2, z 16.95-17.5, above the hood, 5 cm proud of the mullions |
| spurious east walkway rail (low) | removed; the west rail's glass infill is now its own collidable object (`F_Bridge_W_guard`, SOUTH) so the light-well drop is guarded |
| coplanar copings (low) | rooftop copings rise to ztop + 0.025; S2 white jamb stops 1 cm short of the corner mullion; the step coping sits 1 cm above the N coping |
| hidden S2 glass (low) | S2 below the plaza (z 0-13.76) is glazed only under the walkway (u -32.83..-30.6) |
| F__world_columns name (low) | now `F_Undercroft_columns` |
| pavilion roof edge (low) | the pano shows a sloped steel-framed glass canopy over the door at transom height, not a full-length roof projection: modelled as such (1.3 m deep, `MAT_GlassRail` + `MAT_MullionDark` frame, detail / cm_collide 0) over the east 4.2 m of the N face; the flush fascia stays |
| NOTES wording (low) | M_Bridge is an open walkway deck (NOTES.md and massing.py docstring) |
| east faces unverified (low) | not changed: no pano from the Wean side was reached |

Re-checks: `hero.mjs verify --accept-iou ...`: ok, `iou_lidar_tolerant` 0.887 (was 0.8861), roof median 0.03, p95 0.21,
model-only cells 0, lidar-only 270. `hero.mjs stats`: 8,298 tris, 97 objects, 19 materials, glass naming and signs ok,
SHADOW 300, COLLIDER 1,101 (no collapse). Pack: 219.4 kB, 8 meshes / 19 primitives, 8,274 tris, ok.
WORKBENCH renders (render lock) of the west-bay step, the south wall from the Mall plaza, the pavilion N face and the
north yard confirm the fixes.
