# 201 S. Craig St. (`craig_201`, OSM way/173057992): independent fidelity review

Reviewer pass 3, 2026-12-13. I did not build this model and changed nothing in it. The .blend was never saved: all
checks ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`). Chrome and the Blender
renders held the `craig_201` render-lock slot and released it after use.

Model: `CRAIG_201` in `blender/craig_201.blend`, built by `src/massing.py` and `src/facades.py`: 53 mesh objects,
5,628 tris, 12 materials.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me (`hero/verify.json`, `hero/stats.json`).
- A world-space audit of every object in grid G (+5.525 deg). It covered bounds, tris, materials, `cm_collide`, `text`,
  zero-area faces, manifoldness and signed volume.
- Ray casts on `REF_terrain` at every stoop, and the top faces of `F_Entry`.
- `src/_audit.json`, which assigns each lidar-only cell to its owner.
- Review renders in `renders/review/` (WORKBENCH, REF hidden except the terrain): `top`, `obl_000`..`obl_315` (r 48 m,
  z 36), `cu_craig_door`, `cu_henry_entry`, `cu_east_door`, `st_craig_sw`, `air_s_slot`. Also the facade pass's
  `renders/facades/v1..v6`.
- Google imagery, viewed only and never saved:
  - Street View, Sep 2026, pano `fLDdWgq9…` (Craig x Henry NW corner), heading 130, with zooms on the door and the
    upper floors.
  - Street View, Sep 2026, pano `5UmyRvj9…` (in front of 203), headings 60 and 20.
  - Street View, Nov 2024, pano `3iSTYAGs…` ("4699 Henry St"), headings 185 and 140, with a zoom on the entrance.
  - Street View, Nov 2024, pano `6Hh7qyQp…` ("4611 Henry St"), heading 225, with zooms on the E end.
  - Google 3D oblique from the N (heading 180, tilt 50).

**Location check:** the Craig face pano shows the Henry St street sign, with the PNC Bank across Henry. The building
stands at the SE corner of S. Craig and **Henry** St, as NOTES says. The task text ("corner of Fifth Ave") is wrong, so
the manifest name and notes should say Henry St.

## Scorecard (1-5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.06 m, p95 0.38 m, bias -0.06, `cells_model_only_beyond_1m` 0, `model_max_z` 19.02 = `dsm_max_in_footprint`. The worst cells are the parapet tops (model 17.22 vs DSM 17.6: the 1 m DSM catches the 17.6 parapet) and the ridge between cell centres. The IoU gate is missed (`iou_lidar_tolerant` 0.6404), but `_audit.json` puts every lidar-only cell outside the outline: 203 S. Craig (way/172658859), 4612 Henry (way/173059417), the Craig-corner and Henry St street trees, wires and the fence. **The `--accept-iou` waiver is justified.** |
| Massing | 5 | Matches the Google 3D N oblique: the long grey gable, the cream N cross gable just E of centre, the small paired-window dormer N_C at the E end, dormer N_B with the brick chimney on its W side, and the flat corner block with the bay and cream top floor. Street View confirms that the corner block and bay step ~1.2 m forward of the main block's Henry wall (NOTES' open question on v 173.20 is settled). The corner block is 3 storeys, as the facade pass corrected. |
| W face (S. Craig) | 4 | Very faithful. The "201" door is at the N end in a limestone surround, with the dark hood, the 3-tablet limestone panel above (confirmed: 3 tablets) and 2 risers. S of it, the storefront on the limestone water table with basement lights. There are 3 windows on each of the 2 upper floors, and a thin coping. Missing: the tenant directory board on the pier N of the door (defect 3). |
| N face (Henry) | 4 | Bay rhythm, the entrance group (white starred surround, flat bracketed hood, oculus, the white-cased window above), the fire escape spanning the 3 entrance bays, the dark stone plinth with basement lights, the bracketed cornice, the 2-window N bay, and the corner block's 4 + 4 windows with the cream top floor and brick corner pier all match `3iSTY…` h185 / h140. Small misses: the door leaf (defect 4), the oculus ring colour (5) and the fire-escape bracket count (6). |
| E face | 3 | The cream gable with one window and the AC box, the 3-light 2nd-floor window, and the S-end side door all match `6Hh7…` h225. Missing: the steel-railed stair and door at the NE corner (defect 1). The 2nd floor lacks a narrow window S of the 3-light, and the 1st floor shows one window where the model has two (defect 2). |
| S face | 3 | Not verifiable: there is a ~0.5 m slot behind 203, and E of 203 it faces 203's rear yard. Leaving the corner block's S face and the W part of the main S wall blank is consistent with the Sep 2026 view from the S. The 3 bays E of 203 are ASSUMED (noted in NOTES). |
| Roofs | 5 | Ridge 19.02, both 48 deg slopes with box gutters, the N cross gable (ridge 18.58, cream face, bargeboards, finial), the S cross gable, dormers S_1 and the SE shed, the chimney with its corbel cap, and the brick W gable end over the stepped E parapet. All agree with the lidar planes, the Google 3D view and Street View. |
| Entrances & street | 4 | Three entrances, each at the right level. "201" (Craig): landing 7.02, step 6.85, grade 6.67 → risers 0.17 / 0.18. Henry hall: landing 7.05, steps 6.90 / 6.75, grade 6.62 → 0.15 / 0.15 / 0.13, between brick planters (tops 7.30-7.36) as in Street View. E side door: 6.95 vs 6.79 → 0.16. All are in `CRAIG_201_ENTRY` (they collide), and no rail blocks a door. The fire escape is `cm_collide = 0` at 10.9-12.7. One entrance is missing (defect 1). |
| Ground contact | 5 | Massing base 6.18, under the DEM everywhere (6.48-6.96). The plinth follows grade. Nothing floats or is buried in any render. |
| Model quality | 5 | 5,628 tris (≤ 60k). SHADOW 228 / 3,000, COLLIDER 3,837 / 16,000. Glass is `MAT_Glass` only, and all 12 material names are shared ones. All 17 massing objects are closed with positive volume, and there are 0 zero-area faces. Every `*_detail` object and `SIGN_1` has `cm_collide = 0`. Skins sit 0.10 m proud, with glass at 0.03, so there is no z-fighting with the massing. `SIGN_1` is a 10-tri panel 0.03 m proud of the surround. |
| Signs | 4 | `SIGN_1` "201" is correct and sits on the frieze over the Craig door, where the real numerals are. No tenant sign is on the building in Sep 2026 or Nov 2024. The task names Oliverio Hair & Nails, and Google lists Peoples Travel Agency and Deep Dive Dream Center here, but none of them has a fascia or window sign. Leaving them out is correct (the "FOR RENT" placard is temporary). Optional: the stars either side of "201" (defect 7). |

## Lidar metrics (re-run, no waiver)

- `roof_residual_median_abs` 0.06, `roof_residual_p95_abs` 0.38, `roof_bias_median` -0.06, cells_compared 27
- `iou_lidar_tolerant` 0.6404, `iou_lidar` 0.5106, `iou_osm` 0.9012
- `cells_lidar_only_beyond_1m` 169, `cells_model_only_beyond_1m` 0
- `gate_missed` and `targets_missed`: IoU only. The p95 0.38 m is inside the 1.0 m target.

Waiver reason for the manifest: "all lidar-only cells are outside the outline: 203 S. Craig (way/172658859), 4612 Henry
St (way/173059417), and the Henry St / Craig corner street trees, wires and fence (src/_audit.json)".

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The NE corner stair and door are missing.**
- **Where:**
  - At the NE corner of the main block, about u -238.0..-235.95, v 171.0..173.6 (G).
  - World ≈ (-252.0, 148.9). Grade there is 6.63-6.71.
  - The nearest modelled parts are `F_N_MainE_skin` / `F_N_MainE_detail` (N face, u -243.7..-235.85) and
    `F_E_Main_skin` (E face, v 165.1..172.1).
- **Evidence:**
  - Street View `6Hh7…` (Nov 2024, 4611 Henry St), heading 225, zoomed: a stair with dark steel handrails runs along the
    building at the NE corner, with a dark doorway right at the corner.
  - The massing pass recorded the same thing: "a side door on the ground floor, up a concrete / steel stair with a
    landing, at the N end (u -235.95, v ~170-172)".
  - The facade pass modelled only the S-end side door (v 166.55), so this entrance was lost.
- **Fix:**
  - Re-check in `6Hh7…` (headings 210-235, zoomed) and `3iSTY…` (heading ~110) which way the stair goes:
    - up to a ground-floor door at the E end of the N face or the N end of the E face, or
    - down to a basement door.
  - Then add it to `src/facades.py`:
    - a dark door (MAT_DarkBronze leaf, ~0.9 × 2.1 m) in the skin;
    - a concrete stair and landing in `CRAIG_201_ENTRY`, risers ≤ 0.18 m, reaching grade;
    - `MAT_RailSteel` handrails in `RAIL_DETAIL` with `cm_collide = 0`.
  - If it is a basement areaway, model the stair going down with a rail round the opening. Keep the collider walkable
    (no lip across the sidewalk).
  - Add a row for it to the NOTES "Entrances" table.

### LOW

**2. The E face window layout differs.**
- **Where:**
  - `F_E_Main_skin` / `F_E_Main_detail`, u -235.95, v 165.1..172.1.
  - 2nd floor z 11.80-13.75; 1st floor z 8.60-10.60.
  - World, E face centre ≈ (-251.1, 145.1).
- **Evidence:** `6Hh7…` h225 (low resolution, soft):
  - The 2nd floor reads narrow / wide 3-light / narrow. The model has only the 3-light and the N narrow window.
  - The 1st floor shows one window, about mid-face, plus the S-end door. The model has two windows.
- **Fix:**
  - Add a narrow 1-over-1 (~0.7 m) S of the 3-light window on the 2nd floor, at about v 166.0-166.7, over the side door.
  - Confirm the 1st-floor count in the pano. If it is one, drop the N one and centre the other at about v 168.8.

**3. The tenant directory board at the "201" door is missing.**
- **Where:** on the brick pier between the Craig door surround and the NW corner, u -264.6, v ≈ 172.45..172.75,
  z ≈ 7.7..8.7. World ≈ (-279.9, 146.3).
- **Evidence:** in `fLDd…` h130 zoomed, a dark board with ~8 light tenant strips hangs on that pier, beside the
  temporary "FOR RENT" placard. The strips are not legible.
- **Fix:**
  - Add a thin panel (0.30 × 1.0 × 0.03 m, MAT_DarkBronze) in `TRIM_DETAIL` with `cm_collide = 0`.
  - Do not make it a `SIGN_` with invented text. A `SIGN_` with text `(tenant directory)` is acceptable if a node is
    wanted.

**4. The Henry hall door leaf is wrong.**
- **Where:** the door in `F_N_MainW_skin` / `F_N_MainW_detail` at u -252.6, v 172.0, z 7.05..~9.2 (`cu_henry_entry.png`).
  The model has a brown leaf with a small light.
- **Evidence:** `3iSTY…` h185 zoomed shows a black-framed, almost fully glazed door, like the Craig door.
- **Fix:** give the leaf a MAT_DarkBronze frame (~0.10 m) and a full MAT_Glass panel, recessed 0.03 m. Keep the white
  surround, the hood and the directory panel.

**5. The oculus ring colour is wrong (soft).**
- **Where:** the oculus over the Henry hood, about u -252.6, z ~10.9 (limestone ring in `F_N_MainW_*`).
- **Evidence:** in `3iSTY…` h185 zoomed, the ring reads reddish-brown (brick or painted stone) around a white sash ring,
  not pale limestone.
- **Fix:** optional. Make the outer ring MAT_BrickRed (or a darker brick) and keep a thin MAT_TrimWhite inner ring.

**6. The fire escape has too few brackets.**
- **Where:** `F_FireEscape_detail`, u -255.42..-249.78, z 10.93..12.72.
- **Evidence:** `3iSTY…` h185 shows about 6 diagonal brackets under the deck. The model has 4.
- **Fix:** optional. Use 6 evenly spaced brackets (still `cm_collide = 0`, ~+100 tris).

**7. The door friezes have stars (optional).**
- **Where:** `SIGN_1` (Craig, "201") and the Henry surround frieze.
- **Evidence:** the real friezes read "★ 201 ★" (Craig), and the Henry pilaster caps carry stars.
- **Fix:** optional. Set `SIGN_1` `text` to `★ 201 ★` only if the runtime font has the glyph (real glyphs only, never
  strokes). Otherwise leave it as is.

## Not defects (checked)

- **Corner block line v 173.20:** confirmed. The corner block and bay stand ~1.2 m forward of the main block's Henry
  wall, with the downpipes at the junction.
- **Craig upper floors:** 3 windows per floor on 2 floors, the top floor brick on Craig and cream on Henry behind the
  brick corner pier. This matches `fLDd…` h130.
- **Chimney and N_B:** the chimney is W of N_B, and N_B's single window is in its W half. This matches `3iSTY…` h185 and
  the Google 3D view.
- **Henry stoop:** 3 risers between the brick planters, with planters reaching the sidewalk. This matches Street View.
- **No rooftop units on the corner block:** Google 3D shows only the brick W gable end of the main roof at the junction,
  which is modelled.
- **No overlap with craig_203:** 203's N eave line (v ≈ 164.26 in this grid) is 0.34 m clear of 201's S parapet
  (v 164.60).
- **Integrate notes (shared files, not lane work):**
  - The manifest needs `cmu: false`.
  - Landscape items stay with the landscape skill: the corner lamp with the CMU banner, the bus-stop and parking signs,
    the bike rack, the hedges, and the trash bins in the E yard.

## Fixes after review (export pass, 2026-12-13)

All fixes are in `src/facades.py` (re-runnable; it rebuilds every facade collection and saves the .blend).

| # | Severity | Fix |
|---|---|---|
| 1 | medium | **NE corner door and stair added.** A dark MAT_DarkBronze door (0.90 x 2.10 m, glazed upper light, limestone lintel) at the N end of the E face, v 170.80..171.70, sill 7.30, with the plinth cap broken at it. A concrete landing (u -235.85..-234.65, v 170.55..171.95) at the sill in `CRAIG_201_ENTRY`, then 4 steps running N along the E wall line to the Henry St sidewalk (treads 0.30 m, tops 7.16 / 7.02 / 6.88 / 6.74, foot at v 173.15 where grade is 6.57: risers 0.14 x 4, last 0.17). MAT_RailSteel handrails on both sides and across the landing's S end, in `RAIL_DETAIL` (`cm_collide = 0`). Direction (up to a ground-floor door) follows the massing notes: Chrome stopped responding in this pass, so the pano could not be re-checked. Added to the NOTES Entrances table. |
| 2 | low | E face: one 1st-floor window centred at v 168.80 (was two); the 2nd floor now reads narrow (v 166.0-166.7) / wide 3-light / narrow. |
| 3 | low | Tenant directory board: a 0.30 x 1.00 x 0.03 m MAT_DarkBronze panel on the brick pier N of the "201" surround (v 172.80..173.10, z 7.70..8.70), `TRIM_DETAIL`, no text. It sits on the pier rather than at the review's v 172.45..172.75, which is the limestone pilaster. |
| 4 | low | Henry hall door: full MAT_Glass leaf behind a 0.10 m MAT_DarkBronze frame (0.03 m proud of the glass, taller bottom rail), plus a pull. Surround, hood and mailbox panel unchanged. |
| 5 | low | Oculus: outer ring MAT_BrickRed (r 0.34-0.42) with a thin MAT_TrimWhite sash ring (r 0.30-0.34). |
| 6 | low | Fire escape: 6 evenly spaced diagonal brackets (was 4). |
| 7 | low | Not done (optional): stars on the "201" frieze. The runtime draws signs with canvas fonts whose star glyph is not guaranteed, and strokes are not allowed, so SIGN_1 stays "201". |

Checks after the fixes:
- `facades.py` stoop print: NE grade 6.57 vs last tread 6.74 (riser 0.17); the other three stoops are unchanged.
- `hero.mjs verify --accept-iou`: roof median 0.06, p95 0.38, bias -0.06, `iou_lidar_tolerant` 0.6404 (waived, reason
  above), `cells_model_only_beyond_1m` 0, model top 19.02 = DSM top. `gate_missed` [], ok.
- `hero.mjs stats`: 5,914 tris, 12 materials, glass MAT_Glass only, SHADOW 228, COLLIDER 4,060 (not collapsed).
- Render `renders/fix/ne_stair.png`: the door, landing, steps and rails sit on grade at the NE corner.
- Pack: `public/models/craig_201.glb` 200.3 kB, 8 meshes, 12 primitives, 5,904 tris, OK.
