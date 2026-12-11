# Frick Fine Arts Building (`frick_fine_arts`, OSM way/810149910): independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it. The .blend was never saved: every check
ran headless (`blender -b`) from throwaway scripts in the session scratchpad, with no `save_mainfile`. Every render and the
Chrome session held a `render-lock.mjs` slot (`frick_fine_arts`), released afterwards.
Plan numbers use the NOTES.md frame (TH = 59.4 deg; u NE, v NW, front = +v toward Schenley Plaza).
Model: `FRICK_FINE_ARTS` in `blender/frick_fine_arts.blend` (219 mesh objects, 29,138 tris, 7 materials).
University of Pittsburgh, not CMU: the manifest needs `"cmu": false`. The Mary Schenley fountain is landscape.

Evidence (copies in `renders/review/`):
- `hero.mjs verify` (no waiver, `verify_nowaiver.json`) and `hero.mjs stats`. Both match NOTES.
- A world-space audit of all 219 objects (`audit.json`): bounds, zero-area faces, the distance from every glass face back to
  the opaque surface behind it, a coplanar scan (face centre within 4 mm of another object's face, |n.n'| > 0.999), and
  each object's lowest vertices against `REF_terrain`.
- The collider, built in memory with `kit/proxies.build_all`:
  - a walk search on it plus `REF_terrain` (`walk.json`): 0.15 m grid, steps <= 0.36 m (`motor.ts` STEP), body radius 0.28,
    1.8 m headroom. It ran from both horseshoe stair feet to all three front doors, and from 8 m out to the service door;
  - a hole probe (`collider_probe.txt`): 72 headings x 15 heights of horizontal rays, compared with the visual model.
- The raw lidar points (`src/_uvz.npy`) binned at 1 m over the ridge deck, to place the rooftop unit.
- Renders. WORKBENCH with backface culling on, as the runtime culls:
  - top-down and 8 obliques at 45 deg steps, 150 m out and 95 m up;
  - two obliques matching the Google 3D views (`g_ssw`, `g_se_rear`);
  - eye level at the front axis, both front obliques, the SW stair foot, the entrance terrace, the SW and NE sides, the rear,
    the service door and the cloister court;
  - a cupola close-up and a court aerial.
- Google Maps 3D, viewed only and never saved:
  - top-down;
  - obliques from the NW (front), SE (rear, two zooms) and SSW (SW side and SW annex);
  - the NE is under trees.
  - Street View user panoramas at the Mary Schenley fountain (Apr 2024, May 2014 head-on).

## Scorecard (1-5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof residual median 0.134, p95 0.269, bias -0.130 over 795 cells; the bias is the 1 m max-surface DSM on 0.40 slopes, and the per-point check in NOTES gives a median of 0.046. Model max 22.24 against DSM 22.12; the hip caps sit 0.09 over the apex. `iou_lidar_tolerant` 0.8743 misses the gate. The waiver is justified: I sampled the lidar-only cells and they are tree crowns on the NE side and the W/NW corners. The 39 model-only cells are the 2.0-2.45 m SW annex and the terrace balustrade, both between the 2.0 m and 2.5 m coverage thresholds. One small misplacement: the rooftop unit (defect 6). |
| Massing / silhouette | 4 | The Google 3D top-down and the NW, SE and SSW obliques agree: the U of hipped wings round the open cloister; the two front pavilions and the recess; the horseshoe stair; the square rotunda block on the rear centre under the octagonal drum and tile pyramid (no lantern, as the lidar shows); the rear annex terrace; the long low SW annex with the curving path beside it; and the flat ridge deck strips. Not independently checked: the 0.6 m rotunda projection on the SE. |
| Facades | 3 | The front matches Street View: 2 bays per pavilion; tall lower lights and square upper lights under the frieze; the small high recess windows; three panelled doors with hoods, the centre one higher; the roundel; the lantern posts. The cloister arcades, the rotunda's three pairs of arched windows and the 3-upper-only SW end of the rear wing also match. Two elevations are spaced evenly rather than counted, and Google 3D disagrees with both (defects 2 and 3). The rotunda's lower slit windows are missing (defect 7). |
| Roofs & ground contact | 4 | All main slopes share 0.40 and a 13.3 ridge, and they fit the lidar. Every massing wall runs below grade. The doors sit on their floors: the three front doors at 2.45 on the 2.45 terrace, and the service door at 0.70 on grade 0.72. Nothing floats. Deducted for the SW-annex coping that lies coplanar on the annex deck (defect 5) and for the rooftop unit offset (defect 6). |
| Entrances & street | 4 | Collider walk: both stair feet reach all three front doors. From the SW foot (plaza 1.02) the paths are 22.8-33.4 m; from the NE foot (0.90), 27.1-30.0 m. Max riser 0.173, max drop 0.021, and the door landing is at 2.45. The service door is reached over 10 m of grade with a max step of 0.032. No rail, lantern or pedestal blocks either approach. Deducted because the horseshoe stair's form is fitted to the lidar balustrade arcs rather than seen in a photo. Street View agrees with arms that leave the terrace outward at both pavilions, but the flights themselves are not visible. |
| Model quality | 3 | Budgets are fine: 29,138 tris (<= 60k), 7 materials, SHADOW 424 / 3000, COLLIDER 14,422 / 16,000, glass naming ok. The collider probe found no holes (0 of 1,080 rays). But the rotunda's arched glass and the 8 drum oculi lie 4-5 mm over solid limestone and visibly z-fight at about 150 m (defect 1). All other glass is 6-8 cm over a solid face (defect 4). The SW-annex coping is coplanar with the annex deck (defect 5). 1 zero-area face. |
| Signs | 4 | `SIGN_1` is a 6-face panel with the real wording, `text` "HENRY CLAY FRICK\nFINE ARTS BUILDING", `cm_collide` 0, over the roundel at 8.45-9.40. The `roman` / carved style is written up in NOTES for the integrate step. I could not read the inscription itself in Street View (2014, too far). |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.134, `roof_residual_p95_abs` 0.269, `roof_bias_median` -0.130, `iou_lidar_tolerant` 0.8743, `iou_lidar`
0.7888, `iou_osm` 0.8652, `cells_lidar_only_beyond_1m` 390, `cells_model_only_beyond_1m` 39, `model_max_z` 22.24, `gate_missed` [iou],
`targets_missed` [iou, model-only cells]. The waiver proposed at the end of the NOTES "Facades" section is accurate and can be used as written.

## Prioritized defects

### HIGH

**1. The rotunda's arched windows and the eight drum oculi lie 4-5 mm over solid stone, so they z-fight and vanish from mid-distance.**
- **Where:**
  - `F_Rotunda_Arch` .. `F_Rotunda_Arch.005` (`FRICK_FINE_ARTS_WINDOW_DETAIL`): 66 glass faces **0.005 m** in front of
    `M_CupolaBase`'s SE face (v 189.6). Centre world (-450.1, -389.8), z 10.9-13.1.
  - `F_Drum0_Trim` .. `F_Drum7_Trim`: the oculus glass discs (MAT_GlassDark) are **0.004 m** in front of `M_Drum`, at z 17.85.
    The drum axis is world (-457.0, -385.6). The coplanar scan also lists them as same-facing glass-on-limestone overlaps of
    0.4-0.8 m2 per face.
- **Evidence:**
  - `audit.json` `glass_behind_top`: 66 + 8 x 18 glass faces with <= 0.01 m to an opaque face. The 214 such faces are all here.
  - Depth step d^2 / (near * 2^24) with near 0.1 is 5 mm at about 90 m. The cupola is the landmark seen across Schenley
    Plaza (100-250 m) and from the Cathedral of Learning.
  - Blender's own depth buffer already loses them: in `obl_SE.png`, `obl_E.png` and `obl_NE.png` (150 m) only 1-2 of the
    4 facing oculi show, and the rotunda arches break up. In `cupola_close.png` (about 50 m) all of them read.
- **Fix:**
  - Rotunda SE face: give it the treatment every other wall got. Move `M_CupolaBase`'s SE wall in 0.30 m and skin it with
    `skin()` holes for the six arches, then place the glass with `window_module` at -D + 0.15 as on the other walls.
    Alternatively, cut the arches out of the massing face.
  - Drum: put each oculus glass at the back of a real reveal, or at least 0.12 m proud of the `M_Drum` face, inside the
    ring. Make the ring 0.20 m deep so it reads as the reveal.
  - Re-run the glass-behind audit: no glass may be within 0.10 m of an opaque face. Then check a 150 m oblique.

### MEDIUM

**2. The SW (and probably the NE) wing sides have 9 bays at about 4.2 m; Google 3D shows about 5.4 m bays, so about 7.**
- **Where:**
  - `F_SW_Win` .. `F_SW_Win.017` and `F_SW_Trim` on the SW face u -586.55, v about 206 to 244.25. Centre world
    (-492.2, -390.3).
  - The mirror `F_NE_*` on u -542.4.
- **Evidence:** compare the Google 3D SSW oblique with the matching model view `g_ssw.png`. The rear-wing SW end (16 m)
  sets the scale:
  - Google: the first window pair is about 5.2 m from the step at u -588.1 / v 206, and the pitch is about 5.4 m. That gives
    3 visible pairs before a tree, and about 7 over the wing.
  - Model: the first pair is 2 m from the step, at a 4.2 m pitch.
  - The model's lower and upper windows line up vertically, as Google's do; only the spacing is wrong.
  - The NE side is hidden by trees (NOTES), so the mirror count there is equally unverified. The front pavilions, which
    Street View shows as 2 bays each, keep their spacing.
- **Fix:**
  - Respace the SW side to 7 bays: `bays(s0, s1, 7)` with the first axis about 5.2 m from the step. Confirm the count with a
    closer Google 3D pass, or with a Pitt photo of the SW (Schenley Drive Extension) side, before choosing between 7 and 8.
  - Apply the same count to the NE side unless a photo shows otherwise.

**3. The rear wing's SE face carries two full storeys of windows (3 + 6 bays), but Google 3D shows it blank.**
- **Where:** `F_Rear_Win` .. `F_Rear_Win.017` and `F_Rear_Trim` on v 190.27.
  - SW of the rotunda: u -586.55..-573.9, centre world (-459.0, -402.4).
  - NE of the rotunda: u -555.5..-531.2, centre world (-440.2, -370.6).
  - Also `F_NExtE_Win*` on the NE-extension end, u -531.2.
- **Evidence:**
  - In two Google 3D SE obliques (zoomed), both rear wing faces read as plain light ashlar. The same texture clearly shows
    the rotunda's six arched windows and two narrow slits below them, so 1.45 m windows would show.
  - The model's `g_se_rear.png` and `eye_rear.png` show 18 framed windows there.
  - NOTES (massing) also expected "tall plain walls" at the rear wing ends.
  - The University Art Gallery and the library stacks are plausible windowless rooms behind this face. Trees hide the
    lowest 2-3 m.
- **Fix:**
  - Drop the upper and lower window rows on both rear wing faces, keeping the plinth, string course and cornice. They
    become `plain_wall` runs.
  - If a photo of the park side shows ground-floor windows, keep only those.
  - Re-check the NE-extension end (u -531.2) the same way. Its 6 windows face the trees and the Schenley Drive bridge.

**4. All other glass sits 6-8 cm over a solid face, which z-fights from about 300 m (and in the LOD1 shell).**
- **Where:**
  - Every `window_module` placed at `-D + 0.06` (`src/facades.py`, `window()`): the glass is 0.06 m in front of the inset
    massing walls `M_Wall_*` (126 faces).
  - The cloister arcade glass `F_Arc*_Arch` is 0.08 m in front of `M_Cloister_*` (198 faces).
- **Evidence:** `audit.json`, histogram `<=0.07`: 80 and `<=0.2`: 198. The depth step reaches 6 cm at about 310 m. That is
  further than most views of a 2-storey building, but the far shells and the views from the Cathedral of Learning and
  Schenley Bridge are at that range.
- **Fix:** place the window modules at `-D + 0.15` (15 cm reveal, 15 cm clearance; the step is 0.15 m at about 500 m).
  Shift the arcade glass forward the same way, or set the walk block 0.15 m further back.

### LOW

**5. The SW annex coping is coplanar with the annex deck, so they z-fight.**
- `F_Annex_Copings` lies same-facing on `M_SWAnnex`'s top at z 1.95: 6.43 m2, centre about world (-480.8, -421.4).
- The coping was kept flush on purpose, to avoid growing the model-only threshold cells.
- **Fix:** keep it flush, but stop the deck 0.45 m short of the coping edges (or delete the deck faces under the coping), so
  the two never overlap. Or lift the coping 0.02 m and accept one more threshold cell.
- Also: the rear-annex parapet copings meet the parapet tops back to back (opposite-facing, so invisible). No change needed.

**6. The rooftop unit is about 1.2 m SW of where the lidar puts it.**
- `F_Roof_Units` sits at u -581.3..-578.2, v 198.9..201.4, top 14.45.
- The raw points above 14 m (`src/_uvz.npy`) put the unit at **u -580..-577, v 199..202** (14.38-14.47).
- Verify's two worst cells are this offset: (-467, -395) model 13.3 against lidar 14.41, and (-467, -398) model 14.45
  against lidar 13.4.
- **Fix:** shift the unit +1.2 m in u and +0.4 m in v.

**7. The rotunda's SE face is missing the two narrow slit windows under the arched windows.**
- Google 3D (SE oblique) shows two tall narrow dark openings in the rotunda's SE face, between the annex parapet (7.75) and
  the arched windows (10.9). They line up under the outer arch pairs.
- In the model that zone is plain wall: `M_CupolaBase` SE face, z 8-10.5, about u -571 and -558.
- **Fix:** add two slit windows, about 0.5 x 1.8 m with a sill at about 8.4, in the same skin as defect 1. Treat this as
  low confidence: Google's mesh is soft there.

**8. Small model-quality items.**
- 1 zero-area face somewhere in the model.
- `F_Entrance_Lanterns` has 4 glass faces coplanar with its own bronze (a small flicker on the lantern heads).
- **Fix:** run `bmesh.ops.dissolve_degenerate` in `emit()`, and inset the lantern glass 0.01 m.

### Not defects / accepted

- `hideProcedural` stays `[]`. The only OSM neighbour in `ref.json` is the Carnegie Library (way/31899524), a separate building.
- The cupola height follows the lidar: apex 22.15, about 20 m above the rear grade, not Wikipedia's "45 feet".
- The cloister arcades are glazed. I could not confirm this from imagery: the Google 3D arches read dark. But the Lochoff
  paintings hang in the walk, so the glazing is a reasonable choice. The arch counts I could see (4 on the far side in two
  obliques, others hidden by pins) do not contradict 5 / 4.
- The opposite-facing coplanar pairs in `audit.json` are back-to-back faces and can't be seen:
  - the drum eave top under the drum roof;
  - the cloister lean-to mitres;
  - the balustrade bottoms on the treads;
  - the window frames against the jambs.
- The front-door sill (2.45) and the terrace (2.45) are flush, with no threshold lip: the walk search confirms it.
- In Street View the front matches what NOTES describes, including the clipped evergreens flanking the doors and the hedge
  and lawn in front of the terrace (landscape hand-off).

## Fixes after review (export pass, 2026-12-11)

All fixes are in `src/facades.py` (re-runnable; it re-runs `massing.py` in-process with string edits and saves). The
pre-fix script is kept as `src/facades_prefix.py.bak`. Check renders: `renders/export/` (obl_SE 150 m, rear_se, ssw, ne_side).

1. **(high) Rotunda arches and drum oculi.** `M_CupolaBase`'s SE wall now stands D = 0.30 m back (v 189.9). The new
   `F_Rotunda_SE_Stone` skin is on the old wall line (v 189.6), from below grade to 14.5, with end caps. It has real
   reveals for the six arched windows, and the arch glass sits at -D + 0.15. Each drum oculus is now a 0.22 m-deep
   moulded ring, with its glass disc 0.12 m proud of `M_Drum`. In the 150 m SE oblique, all four facing oculi and all six
   arches read.
2. **(medium) Wing sides.** The SW and NE sides now have 7 bays (`side_bays`). On the SW the rear axis is 5.2 m from the
   step and the front axis 2.2 m from the pavilion corner, a pitch of 5.25 m. The NE side is the mirror, but its rear axis
   is at 6.0 m so the first surround clears the NE annex (v 209.8). The NE count is still unverified (trees).
3. **(medium) Rear wing faces.** Both window rows are gone, leaving plain ashlar with the plinth, string course and dentil
   cornice. I could not re-check the NE-extension end (u -531.2): the Google 3D Chrome session was lost (another session
   closed the tab group). Its 3 + 3 windows are kept, and the manifest note marks them EST.
4. **(medium) Glass clearance.** Every window module, the recess windows and the cloister-arcade glass now sit at
   GL = -D + 0.15. The doors moved to -D + 0.10. Glass audit after the fix (ray from every glass face back to the nearest
   opaque face): 474 glass faces, none closer than 0.12 m (the oculi). Before the fix, 214 were within 0.01 m. Zero-area
   faces: 0.
5. **(low) SW annex coping.** The annex deck is now at 1.93, under the flush 1.95 coping, so no faces are coplanar.
6. **(low) Rooftop unit.** Moved +1.2 m in u and +0.4 m in v (u -580.1..-577.0, v 199.3..201.8). Verify's two worst
   cells, (-467,-395) and (-467,-398), are gone from `worst_cells`.
7. **(low) Rotunda slits.** Two 0.5 x 1.5 m slit windows (sill 7.95, below the 9.55 parapet course) under the outer
   arch pairs. Low confidence, as the review said.
8. **(low) Mesh hygiene.** `MB.mesh()` now runs `bmesh.ops.dissolve_degenerate`. The lantern glass is inset to
   +/-0.17 and has no top face, and the post has no top, so no glass face is coplanar with the bronze.

Verify (`--accept-iou` with the NOTES waiver): roof median 0.134, p95 0.268, bias -0.129 over 795 cells,
`iou_lidar_tolerant` 0.8743, model-only cells 39, `gate_missed` []. Stats: 27,346 tris, 7 materials, SHADOW 424 / 3000,
COLLIDER 13,110 / 16,000 (no collapse), glass naming and signs ok.

Pack (`--glass-id`): `public/models/frick_fine_arts.glb`, 748.2 kB, 7 meshes / 7 primitives, 27,334 tris, collider
13,108, shadow 422, `ok: true`. Manifest: `data/heroes/frick_fine_arts.json` with `cmu: false`, `hideProcedural` [],
three viewpoints, sources, and a note carrying the entrance coordinates, the SIGN_1 style and the landscape hand-off.
