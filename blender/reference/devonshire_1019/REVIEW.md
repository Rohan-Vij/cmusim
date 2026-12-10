# 1019 Devonshire Road: independent fidelity review

Reviewer pass 3, 2026-12-10. I did not build this model. I changed nothing in it: every probe and render ran from
read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `rv_audit.py`: object audit, massing closure, buried / high-sill glass, coplanar scan, normals heuristic, top-down
  hole rays (adapted from the Spirit House review; output in `audit.txt`).
- `multi.py`: WORKBENCH renders (top, 8 obliques, the 3 Street View pano positions, 10 eye-level views, 7 close-ups);
  `sheet.py` makes `sheet_obl.png`, `sheet_eye.png`, `sheet_close.png`.
- `probe.py`: door sills against the DEM, the rear canopy against the back door, chimney stacks.
- `roofpts.py`: where the model top is more than 0.3 m above / below the raw lidar returns.
- I also re-ran the builder's `src/audit.py` (read-only on the .blend; it rewrites `src/_audit.json` with the same data).

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `devonshire_1019`).

Frame: grid G from NOTES.md (+0.9 deg): `u` east, away from Devonshire Rd (the front faces −u), `v` north toward 1011.
Model: `DEVONSHIRE_1019` in `blender/devonshire_1019.blend`, built by `src/massing.py` + `src/facades.py`. 60 mesh
objects, 8,235 tris, 8 materials, one sign (`SIGN_1` "1019").

Evidence used:
- `hero.mjs verify devonshire_1019` and `hero.mjs stats devonshire_1019`, re-run: identical to the facade pass.
- Google Street View Sep 2023, viewed only (nothing saved or traced):
  - pano 40.4466785, −79.9438183 (world 142.7, 186.4), heading 90, fov 45: the W front head-on;
  - pano 40.4467691, −79.943823 (in front of 1011), heading 125: the NW corner, N gable, the three front dormers;
  - pano 40.4465888, −79.9438131, heading 55: the SW corner (S gable behind the front tree and shrubs).
- Google Maps satellite top-down and 3D obliques from the E (heading 270), SSE (330) and NE (215).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Raw-point roof check (`src/audit.py`, re-run): 2,014 returns, median abs residual 0.047 m, p95 0.25, bias +0.02. 0 model-only cells. Model max z 21.35 (flue tiles) vs chimney returns up to 21.33–21.34. The DSM roof median 0.206 is the documented ridge-cell artefact (only 11 "flat-ish" cells on 45° roofs, all at ridges). `roofpts.py` shows no systematic offset: the >0.3 m disagreements are 1–6 returns per m² at dormer edges. |
| Massing | 5 | Google 3D and top-down match `top` / `obl*`: a side-gabled main block with 3 front and 3 back dormers, end chimneys at both gables through the ridge, a two-storey E–W wing with its chimney at the W end of the ridge, a lower dormered ell (2 dormers N, 1 S), the paved patio S of the wing. The front S and M dormers placed by symmetry are confirmed by Street View and the top-down. |
| W front (Devonshire Rd) | 5 | The head-on pano matches feature for feature: 3 bays, black shutters on all four outer windows, 6/6 sashes, raised quoins at both corners and on both edges of the centre bay, dark downspouts just outside the centre quoins, the red panelled door in a fluted white surround with "1019" over it, two black lanterns, two round columns at the entablature's outer corners with pilasters behind, the round-arched window with a keystone on the portico, the eyebrow cornice over the centre bay (rise about 0.4 m in the photo, 0.35 modelled), the glass-block basement lights, and the two-step stoop. |
| N gable | 4 | The NW pano matches: brick gable, chimney centred through the ridge, two windows per floor (the E one, which NOTES.md marked ASSUMED, is visible), cornice returns. The attic openings are too small in the pano to confirm the quarter-round pair. |
| S gable | 3 | Hidden by the front tree and shrubs in every view; mirrored from N. Plausible, unverifiable. |
| Rear (main E, wing, ell) | 3 | Not visible from the street. Google 3D agrees with the window rhythm on the wing N and S faces, the ell dormers and the NE-corner white canopy, but the opening layout is ASSUMED. The back canopy sits 1.37 m above the back-door head (defect 3). |
| Roofs | 4 | Lidar-fitted 45° planes, arched main-block dormers (they match Street View), brick gables with rake slabs, chimney corbels and caps. But all three chimney caps z-fight with the stack tops (defect 1), and the dormer cheeks are white where they are dark in Street View (defect 2). |
| Ground contact | 4 | `rv_audit.py`: no BURIED glass, every skin buried 0.47–1.26 m, the stoop and back step reach grade, the front door threshold sits on the stoop (9.65 / 9.62). The wing S patio door and the ell E door have sills 0.19–0.22 m above grade with nothing under them (defect 4). |
| Model quality (web) | 4 | 8,235 / 60k tris. `MAT_Glass` and `MAT_GlassLight` are the only glass and are double-sided, the opaque materials are back-face culled. SHADOW 498 / 3,000 (26 massing objects), COLLIDER 2,936 / 16,000. Detail collections carry `cm_collide = 0`. 8 visual materials = the pack's 8-mesh cap, and the sign is its own node. All 26 massing volumes are closed (0 non-manifold edges, positive volume), there are no degenerate faces, and top-down rays find 0 roof holes. The only visible coplanar pairs are the chimney caps (defect 1). |

## Lidar metrics

`hero.mjs verify devonshire_1019`, re-run 2026-12-10, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.206 m | ≤ 0.15 ✘ (DSM ridge artefact, see above; raw-point median 0.047) |
| roof_residual_p95_abs | 0.353 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.206 m | the 1 m max-surface DSM reads ridges high |
| cells_compared | 11 | all next to a ridge |
| iou_lidar_tolerant | **0.5806** | ≥ 0.95 gate ✘ (needs `--accept-iou`), ≥ 0.97 target ✘ |
| iou_osm | 0.785 | |
| cells lidar-only > 1 m | 195 | all vegetation, see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z | 21.35 | chimney returns max 21.34 |

Lidar-only cells (re-run of `src/audit.py`): 126 multi-return tree crowns, 56 shrub / low-canopy cells, 13 crown tops,
none inside OSM or the model. I spot-checked the cluster just E of the ell (u 181.8–183.9, v 177–184): 5–43 returns
per cell with 2.4–12.3 m vertical spread and 10–16 m above ground, which is a tree crown, not an ell extension. The ell's
on-plane returns stop at the modelled rake (u 180.1). **The facade pass's waiver text is fair** and can be used as is.

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating, buried or missing, the massing matches lidar and Google 3D,
the front matches Street View feature for feature, and the budgets pass.

### MEDIUM

**1. All three chimney caps z-fight with the stack tops.**
- **Where:** `F_Roof_caps` (`DEVONSHIRE_1019_ROOFS`). Its `MAT_Concrete` cap top lies in the same plane as the
  `MAT_BrickRed` top of the massing stack:
  - `M_Chimney_N` at z 21.20 (u 162.30–164.45, v 186.95–187.96), 2.17 m² overlap;
  - `M_Chimney_S` at z 21.20 (u 162.30–164.45, v 174.22–175.23), 2.17 m²;
  - `M_Chimney_Wing` at z 20.15 (u 167.70–168.65, v 182.60–183.80), 1.14 m².
- **Evidence:** `rv_audit.py` COPLANAR lines (+Z normals, same z). The cap box in `facades.py` (ROOFS section,
  `gbox(rf, u0 - 0.04, ..., z1 - 0.08, z1, CONC, ...)`) ends exactly at the stack top `z1`. Any elevated camera
  (third-person, the WQED roof, the minimap camera) sees the caps flicker brick / concrete.
- **Fix:** in `facades.py`, raise the cap 2 cm to `z1 - 0.06 .. z1 + 0.02` and start the flue tiles at `z1 + 0.02`
  (top 21.37 vs returns to 21.34, inside the noise; or shorten the flues to 0.13 to keep 21.35). Re-run `rv_audit.py`:
  no `M_Chimney_*` / `F_Roof_caps` pair should remain.

**2. The dormer cheeks are white; the real ones are dark.**
- **Where:** all nine dormers, `M_Dormer_W_S/M/N`, `M_Dormer_E_S/M/N`, `M_Dormer_EllN_W/E`, `M_Dormer_EllS`
  (`DEVONSHIRE_1019_MASSING`). In `massing.py`'s dormer builder, `edge_mi = [1, 1] + [0] * 8 + [1]` (arched) and
  `[1, 1, 0, 0, 1]` (gabled) give the two cheeks `MAT_TrimWhite`.
- **Evidence:** the NW pano (heading 125) shows each front dormer as a white face (casing and arch) with dark grey
  cheeks, the same colour as the slate. The Google 3D E and NE obliques show the back and ell dormers the same way. In
  `sv_nw.png` / `obl090.png` the model's dormers read as white boxes on the roof.
- **Fix:** in `massing.py`, use `edge_mi = [1, 0] + [0] * 8 + [0]` for the arched dormers and `[1, 0, 0, 0, 0]` for
  the gabled ones. Keep the face and back white. No new material, and the shadow / collider are unchanged.

### LOW

**3. The rear canopy floats 1.37 m above the back door.**
- **Where:** `M_RearCanopy` (u 167.25–168.45, v 186.30–188.05, z 12.80–13.05) over the back door on `F_E_MainN_skin`
  (v 186.95, sill 9.38, head 11.43), with the knee braces in `F_Entry_detail` (0.40 m tall, at 12.40–12.80).
- **Evidence:** `probe.py`. The lidar fixes the canopy at 12.99–13.05, and the NE Google 3D oblique shows a white
  hood in that corner. A 0.4 m bracket hood 1.4 m over a 2.05 m door is not a real detail. At 3.6 m over grade it is
  more likely a small porch roof on posts, or the door has a tall transom.
- **Fix (either):** (a) add two 0.12 m square white posts (`MAT_TrimWhite`, TRIM_DETAIL, `cm_collide = 0`) from the
  back step to 12.80 at the canopy's outer corners (u 168.38, v 187.98 and v 186.42), stretch the back step to the
  canopy footprint (u 167.35–168.45, v 186.40–188.00), and drop the knee braces; or (b) keep the braces and add a
  glazed transom over the back door up to about 12.35, so the canopy reads as a door hood. (a) is the more usual form
  for this house type. Record the choice as ASSUMED in the manifest note.

**4. The two rear garden doors have 0.2 m sills with no step.**
- **Where:** the wing S patio door (`F_Wing_S_skin` / `_detail`, u 170.85, v 179.25, sill 9.80, grade 9.58 at 0.3 m
  out) and the ell E door (`F_Ell_E_skin` / `_detail`, u 179.85, v 181.40, sill 9.95, grade 9.76).
- **Evidence:** `probe.py`. The door leaf stops 0.19–0.22 m above the ground, with bare brick below, and the player
  walks up to a step that isn't there.
- **Fix:** add a concrete step to each door in the ENTRY collection, like the back step:
  - wing S door: `gbox(ent, 170.25, 171.45, WV0 - 0.45, WV0 - OFF, g - 0.25, zd - 0.03, CONC, "SEWT")`;
  - ell E door: `gbox(ent, EL_U1 + OFF, EL_U1 + 0.45, 180.80, 182.00, g - 0.25, zd - 0.03, CONC, "NSET")`.

**5. The rear, wing and ell openings and the S gable are assumed.**
- **Where:** `F_E_Main*`, `F_Wing_*`, `F_Ell_*`, `F_S_skin` / `_detail`.
- **Evidence:** none of them is visible from the street. Google 3D agrees with the window rhythm. From the SSE
  oblique the wing S ground floor may have a wider white-framed opening (French doors or a bay) instead of
  window + door + window, but the imagery is too soft to model.
- **Fix:** no model change. List them as ASSUMED in the manifest `note`.

**6. The portico roof top is white.**
- **Where:** `M_Portico` top (u 158.45–159.60, v 179.25–182.95, z 12.70), and `M_RearCanopy` top (z 13.05).
- **Evidence:** both are all `MAT_TrimWhite`. Flat porch roofs are usually membrane or metal. This can't be checked:
  the arched window's sill hides the portico top at street level and the 3D mesh is too soft. A bright white slab
  shows from every elevated camera (`obl090.png`).
- **Fix:** optional. Give the +Z face of both slabs `MAT_Slate` and keep the sides and soffit white.

**7. Harmless coplanar hits, no fix needed.**
- Same-material `MAT_TrimWhite` downward faces at z 15.50: the `M_Main_Roof` soffit against the skin tops of
  `F_W_skin` / `F_E_MainS_skin` / `F_E_MainN_skin`.
- `F_Roof_detail` crown against the `F_S_skin` / `F_N_skin` cornice-return tops at 15.71 (0.02 m², white on white).
- A 0.005 m² `M_Wing_Roof` / `F_E_MainN_detail` sliver.
- The `rv_audit.py` INWARD_FACES list (24) is all false positives of my block-centre heuristic: hidden internal faces
  (the wing walls inside the main block, the chimney inner faces, the portico back), and outward faces of the main E
  wall and dormer cheeks that point toward the neighbouring block's centre.

**8. Integration notes.**
- `SIGN_1` "1019" has no `data/signs.json` style. The real numerals are small and dark on the white transom panel.
  At integration, add a style (dark serif on white) if the default doesn't read like that.
- Site items for landscaping and trees, not this hero:
  - the big front-lawn tree W/SW of the facade (real, keep, and shrink `r` if it clips the cornice);
  - the ornamental tree by the NW driveway;
  - the black lamp post on the front lawn;
  - the brick-edged front walk;
  - the driveway along the N side to the parking pad NE of the house;
  - the paver patio S of the wing.
- `tree_hero_clash.py --hero devonshire_1019` at integrate.

## Notes for the export lane

- **Verify gate:** run `--accept-iou` with the facade pass's waiver text (NOTES.md, "Facades / Checks"). It is fair.
  Leave the roof planes on the lidar fit.
- **Fix order:**
  - Defects 1 and 2 (needed), then 4, then 3 and 6 if there is time. 5 is note-only.
  - Make all the changes in `massing.py` / `facades.py`, then re-run `facades.py` (it re-execs the massing).
  - Then run `verify --accept-iou "…"`, `stats`, `export` and `pack`.
  - Re-run `renders/review/rv_audit.py`: no chimney / cap COPLANAR lines, ROOF_HOLES 0, no BURIED lines.
  - Re-render `sv_nw obl090 chim_n canopy patio` with `multi.py` inside the render lock.
- **Budgets:** ample (8.2k / 60k tris, collider 2.9k / 16k). Do not add a 9th material. `MAT_Slate`,
  `MAT_TrimWhite` and `MAT_Concrete` cover every fix.
- **Manifest:**
  - `hideProcedural`: only this building. 1020 and 1030 Devonshire (ways 544174662 / 544174653) are private and must not
    be hidden.
  - `note`: the assumed rear / wing / ell / S-gable openings and the back porch form.
  - `sources`: the Blockshopper record and OSM; Street View / Google 3D are reference only.

## Fixes after review

Export pass, 2026-12-10. All changes are scripted in `src/massing.py` and `src/facades.py` (pre-fix copies:
`src/massing_preexport.py.bak`, `src/facades_preexport.py.bak`, `src/_pre_export.blend.bak`), applied by re-running
`facades.py` (it re-execs the massing and re-applies box UVs, 1 unit = 1 m, to all 60 meshes).

| # | Defect | Fix |
|---|---|---|
| 1 | Chimney caps z-fight with the stack tops (MEDIUM) | `facades.py` ROOFS: the concrete cap now spans `z1 - 0.06 .. z1 + 0.02` and the flue tiles `z1 + 0.02 .. z1 + 0.15`, so the model top stays 21.35. `rv_audit.py` re-run: the three `M_Chimney_*` / `F_Roof_caps` COPLANAR lines are gone. |
| 2 | White dormer cheeks (MEDIUM) | `massing.py`: `edge_mi = [1, 0] + [0] * 8 + [0]` (arched) and `[1, 0, 0, 0, 0]` (gabled). All nine dormers now have slate cheeks with white faces. |
| 3 | Rear canopy floating over the back door (LOW) | Option (a), ASSUMED: two 0.12 m white posts (`F_Entry_detail`, `cm_collide = 0`) at the canopy's outer corners (u 168.32-168.44, v 186.47 / 187.98) from the step to 12.80, the back step stretched to v 186.40-188.05, the knee braces dropped. |
| 4 | Garden doors with 0.2 m sills and no step (LOW) | Concrete steps in `F_Entry`: wing S door u 170.25-171.45 (top 9.77), ell E door v 180.80-182.00 (top 9.92). |
| 5 | Assumed rear / S-gable openings (LOW) | Note only: listed as ASSUMED in the manifest `note`. |
| 6 | White porch-roof tops (LOW) | `massing.py` `add_box(..., top_mi=1)`: the +Z faces of `M_Portico` and `M_RearCanopy` are `MAT_Slate`; sides and soffits stay white. |
| 7 | Harmless coplanar hits | No change. The re-run audit lists only the same-material white pairs from the review. |
| 8 | `SIGN_1` style | Left for integration (`data/signs.json` is shared). |

Checks after the fixes:
- `renders/review/audit_after_fix.txt` (`rv_audit.py`; the review's output is kept as `audit_before_fix.txt`): no
  chimney COPLANAR lines, ROOF_HOLES 0, no BURIED lines.
- `hero.mjs verify --accept-iou "<facade-pass waiver, updated>"`: ok. iou_lidar_tolerant 0.5806 (waived),
  roof median 0.206 / p95 0.353 (DSM ridge-cell artefact; raw points median 0.047 m), model-only cells 0, max z 21.35.
- `hero.mjs stats`: ok. 8,259 tris, 8 materials, SHADOW 498 / 3,000, COLLIDER 2,952 / 16,000 (not collapsed).
- `hero.mjs export` + `pack --glass-id`: `public/models/devonshire_1019.glb`, 225.5 kB, 8 meshes / 8 primitives,
  8,249 tris, `pack.json` ok.
- Renders in `renders/export/` (`sv_nw obl090 chim_n canopy patio`, inside the render lock): slate dormer cheeks,
  the porch on posts, slate porch-roof tops.
- Manifest `data/heroes/devonshire_1019.json`: `hideProcedural` empty (1020 / 1030 Devonshire are private, not hidden),
  three eye-level viewpoints from the Street View pano spots, sources, and the ASSUMED note.
