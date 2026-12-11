# 4638 Winthrop St.: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it. Every probe and render ran in
Blender `-b` from scripts that never call `save_mainfile`, so the .blend is untouched. Scripts, all in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification. Adapted from
  the beeler_5126 review. Output goes to `audit.txt` and `lidar_only.json`.
- `ptres.py`: raw lidar returns against the model top, binned 0.5 m in G.
- `probe_top.py`: model top h at chosen G points.
- `normals.py`: skin-face normals.
- `multi.py`: WORKBENCH renders.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `winthrop_4638`).

Frame: grid G from NOTES.md. Origin (-147.47, 86.06), rotated +5.85°. +u = ENE toward S Neville St, +v = NNW toward
Winthrop St, `h = Z + 1.11`. Model: `WINTHROP_4638` in `blender/winthrop_4638.blend`, built by `src/massing.py` +
`src/facades.py`. It has 35 mesh objects, 2,705 tris, 10 materials and `SIGN_1`.

Evidence used:
- `hero.mjs verify winthrop_4638` and `hero.mjs stats winthrop_4638`, re-run. Both are identical to the facade pass.
- Raw lidar (`ref.json`, 13,302 points), profiled in grid G:
  - chimney tops and the ridge band;
  - the front-section roof by 0.5 m u band, with the W cornice strip return by return;
  - wall-face returns (0.6 m over grade, under the eave) against every massing wall plane;
  - the rear flat roof and the E end of the front roof.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain):
  - `top`;
  - 8 obliques `obl000` to `obl315` (28 m out, 24 m up; the number is the world heading the camera looks toward);
  - eye level: `front`, `front_ene`, `front_wnw`, `east`, `west`, `entry`, `rear`, `rear_e` and `cornice`.
- Google Street View. Viewed only: nothing was saved or traced.
  - Nov 2024 `-q_HChadnj2jXe5L1HS8Gg` (from the ENE).
  - Nov 2024 `eQg4klWy_lVQ7pQDbZE5ag` (from the WNW).
  - Nov 2024 `dobDNl0xhUhdmGmfeLL7KQ` (W faces).
  - Nov 2024 `juFnjUGe-UvMgHKC3HtX0w` (vestibule E face, E gable).
  - Mar 2025 `WiO3k0NBJ5hVk0b99D_W_Q` (S Neville St: the rear section's E wall, the fire escape, the E chimney).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | **Roof planes:** 1,363 roof returns against the model top give median \|r\| 0.043 m. **Chimneys:** W lidar max h 10.75 against model 10.70 + 0.05 cap; E max 10.11 against 10.08 + 0.05. **Eaves:** W eave u -0.77 (model -0.75); E vestibule eave 11.42 (11.42); E-part front eave v 12.25–12.35 (12.35); rear S edge -0.55 to -0.71 (-0.55). **Front wall:** 62 wall-face returns put it at v 11.83 (IQR 11.76–11.89). The model wall is at 12.05 and its skin at 12.11, so the street face sits about 0.25 m too far forward (defect 2). |
| Massing | 4 | **Confirmed by both lidar and Street View:** the three parts (two-storey front, three-storey gabled main block, three-storey flat-roofed rear), the SE notch, the ridge parallel to the street with gable ends W/E, and the chimneys on the ridge at both gables. **Vestibule:** the facade pass correctly found it to be a flush, full-height E bay with a window pair over the side door. **Misses:** the W bay's raised cornice is about 0.45 m too low (defect 1). A 0.8 × 1.5 m patch at the E end of the front roof is 0.3–0.45 m too high (defect 4). |
| N (front) elevation | 4 | Matches the ENE and WNW panos. **Second floor:** 5 windows (E pair, middle single, W pair), in order and spacing. **Ground floor:** two tall glass-block windows. The WNW pano shows the middle one running down to grade; the E one runs to about 1.2 m under the plaque, and below that it is hidden by the parked car. **Other details:** the "4638" plaque between the E corner and the E glass block at about 1.4 m, three gas meters at the wall foot, and the cornice step between the middle window and the W pair. The step is in the right place but is too short (defect 1). **Main block's third floor:** two windows over the front roof, which matches. |
| E elevation | 4 | Seen in `juFnj…` and the S Neville pano. **Matches:** the vestibule E face with the door on the ground floor and the window pair over it, the mailbox and downspout, the blank E gable under the E chimney, the rear section's E wall (window pair on the second floor, single on the third), and the vent pipe. **Differences:** in Street View the door sits in a deep reveal (a recessed entry with a shadowed side reveal), but the model door is nearly flush (defect 5). The steps and landing come down toward the street, which matches. |
| W elevation | 4 | Seen in `dobDN…`. **Matches:** the front bay's single second-floor window with the white AC sleeve and the meter panel under it, two second-floor windows on the main/rear W wall with a blank third floor, the gable rising to the W chimney, the cornice step, and the white flat canopy near the rear. **Not seen:** the ground floor (behind the garden fence and planting), so the side door under the canopy is assumed. |
| S (rear) elevation | 3 | Only the SE corner and the fire escape are visible, from S Neville St. A black steel stair at the rear's E end reaches the third floor, which agrees with the modelled escape. The lidar landing returns at u 3.9–6.2, h 5.9–6.0 agree too. The window/door layout on the S face is assumed (stated in NOTES). |
| Roofs | 4 | Red-brown low gable with white rakes, white flat rear roof with coping, dark front membrane, chimney caps, gutters. The ridge apex is 0.10 m over the lidar ridge band (model h 9.42, returns p50 9.27 / max 9.32) (defect 6). Two small rooftop items on the rear roof are not modelled (defect 7). |
| Ground contact | 5 | The BURIED list is empty: no glass face is below grade on the sloping sidewalk. Every skin and massing bottom is 0.85–2.75 m under the DEM. The entry landing/steps (`F_Entry`) are buried 0.2–0.56 m, and the fire escape feet sit on the DEM (±0.01). Door sill h -0.30 is at the top of 4 × 0.18 risers from the walk at -1.02. |
| Model quality (web) | 4 | 2,705 / 60k tris and 10 materials (pack merges per material; check the ≤ 8 visual meshes rule at pack time, see notes). Glass is `MAT_Glass` (double-sided) and `MAT_GlassBlock`. Both contain "Glass", and every opaque material is back-face culled. SHADOW is 120 / 3,000 and COLLIDER 2,022 / 16,000. All 9 massing volumes are closed (0 non-manifold edges, positive volume). There are no degenerate faces, and skin normals all point outward. Detail objects have `cm_collide = 0`. There are coplanar sill/reveal pairs (defect 3). |
| Signs | 4 | `SIGN_1` has `text` "4638". It is a 0.34 × 0.26 m box panel (10 tris, `cm_collide = 0`) on the front face at u 10.13–10.47, where Street View shows the plaque. There is no `data/signs.json` style yet (default light text; the real plaque is a small light panel with dark numerals). |

## Lidar metrics

`hero.mjs verify winthrop_4638` (re-run 2026-12-11; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.088 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.192 m | ≤ 1.0 ✔ |
| roof_bias_median | -0.077 m | |
| iou_lidar (raw) | 0.8204 | |
| iou_lidar_tolerant | **0.9521** | ≥ 0.95 gate ✔, ≥ 0.97 target ✘ (explained below) |
| iou_osm | 0.8041 | |
| cells lidar-only > 1 m | 8 | not house structure |
| cells model-only > 1 m | 0 | 0 ✔ |
| model_max_z / dsm_max | 9.64 / 9.50 | W chimney cap; the raw max return there is h 10.75 = Z 9.64 |

**The IoU target miss is not the house.** My classification of the 8 lidar-only cells (`renders/review/lidar_only.json`)
puts all of them in the 6 m ring N of the front wall, at u 10–12, v 13.9–16:
- 3 single-return "solid" cells at h 7.4–11.7 with 0–0.12 m spread: the wooden utility pole at world (-139.07, 101.20)
  and its crossarm;
- 2 DSM-only cells;
- 2 multi-return cells;
- 1 low cell, 2.6 m: the "no parking" sign on the pole.

The verify samples at (-142, 102) / (-141, 102) are u 5–6, v 16: the overhead wires over the S sidewalk. This agrees with
NOTES.md (pole + wires; tolerant IoU 1.000 with them masked). No `--accept-iou` is needed, since the gate holds. The
roof median 0.088 is the DSM max-per-cell bias on the 27° slopes; the raw-point residual is 0.043.

## Prioritized defects

No HIGH defects. Nothing is buried, floating, mis-scaled by more than 0.5 m or missing at the massing level. Every
budget passes.

### MEDIUM

**1. The W bay's raised cornice is about 0.45 m too low, and it overhangs too far.**
- **Where:** the raised cornice/parapet box in `F_Roofs` (`WINTHROP_4638_ROOFS`) across the front of the W bay,
  u -0.77..3.85, v ~12.1..12.35. Its top is h 5.13–5.16 (Z 4.02–4.05); `probe_top.py` reads 5.13–5.16 at
  v 12.20 / 12.33 for u -0.6..3.7. The W return along the front bay's W face is part of the same object.
- **Evidence:**
  - **Lidar.** From u -0.8 to 3.0, the returns at v 11.5–12.1 are at h 5.53–5.67, which is +0.45..+0.60 over the roof
    plane. They rise from the plane at v ~11.0–11.3 to the top at v ~11.7 and **stop at v 12.07–12.11**. On the E
    part (u ≥ 3.5) the front returns lie on the plane (±0.08) and run out to v 12.25–12.35.
  - **Street View.** The WNW pano shows the W bay's cornice top standing about 0.6 m over the E part's cornice at the
    step, with a taller fascia.
  - **Step position.** The lidar puts the step between u 3.0 and 3.5; the panos put it at 3.85. Use about 3.6.
- **Effect:** this is the one distinctive feature of the street face, and at eye level it reads as a minor trim lip
  instead of a raised parapet.
- **Fix** (in `facades.py`, `ROOFS`):
  - Make the W-bay parapet a solid `MAT_PaintedMasonry` false front, with its top (under the coping) at h 5.55 and a
    white `MAT_TrimWhite` crown to h 5.65 (Z 4.54).
  - Extents: u -0.77..3.6, front face at v 12.10 (crown to 12.18), back face at v ~11.45. Optionally slope its back
    top down to the roof plane at v 11.0, as the lidar suggests.
  - Keep the return along the W face (u -0.77..-0.5) at the same top from v 11.45 forward. Behind that, it can fall to
    the current +0.17 parapet (the lidar W strip at v 8.5–10.5 reads +0.1..+0.2).
  - Optional: add the box to `M_Front_Roof` or as a massing object so the shadow proxy carries it.

**2. The front (N) wall is about 0.22 m too far forward, so the cornice is half as deep as the real one.**
- **Where:** `M_Front_Walls` and `M_Vestibule_Walls` front face at v 12.05 (`FRONT["v1"]`, `VEST` front). As a
  result, `F_N_skin` is at v 12.06–12.11, and so are `F_N_detail` (sashes, sills, glass-block joints, meters,
  downspout) and `SIGN_1` (v 12.11–12.13).
  World front-wall middle is about (-143.72, 98.56) and the NE corner about (-137.66, 99.18).
- **Evidence:** 62 wall-face returns (0.6 m or more over grade, h < 4.6) over u -0.9..10.5 have a median v of
  **11.83** (IQR 11.76–11.89). They are consistent along the whole face, including ground-floor returns on solid wall
  (for example u 6.80 / v 11.73 / h 1.06, u 7.68 / v 11.79 / h 1.18, u 8.43 / v 11.71 / h 1.06). The same check on
  the main E gable gives -0.04, so this is not a lidar shift. The roof eave stays at 12.33–12.35, so the real
  overhang is about 0.5 m. The model has 0.24 m.
- **Effect:**
  - the street face and every front detail are 0.22 m proud;
  - the deep cornice shadow is halved;
  - the collider stands 0.22 m into the sidewalk.
- **Fix:**
  - In `massing.py`, set the front wall line to v 11.85 for `FRONT` and `VEST`, keeping `eave_v1` 12.35 and the roof
    slab as is.
  - Re-run `facades.py`. The N skin, details and sign follow `FV1`.
  - Check the E-face items keyed to the front corner (vestibule window pair v 9.75 / 10.85, door v 9.85..10.75,
    downspout, landing v 9.60..10.95). They can stay; just confirm that nothing crosses the new corner at v 11.85.
  - Deepen the cornice soffit/fascia to cover the 0.5 m overhang.
  - Re-run verify. The IoU and roof residuals should not change, since the roof footprint is unchanged.

### LOW

**3. The middle glass-block opening and the third-floor sills are coplanar with their reveals (z-fighting).**
- **Where** (`audit.txt` COPLANAR):
  - Sill tops (`MAT_TrimWhite`) at Z 5.09 (h 6.20) lie on the skins' opening-bottom faces (`MAT_PaintedMasonry`,
    +Z): `F_N3_detail`/`F_N3_skin` (u 8.15 / 5.25, v 8.44), `F_RS_detail`/`F_RS_skin` (u 2.0, v -0.62),
    `F_RE_detail`/`F_RE_skin` (u 7.67, v 1.65) and `F_NS_detail`/`F_NS_skin` (u 8.95, v 3.83).
  - The same happens at the middle glass block, `F_N_detail` sill on `F_N_skin` at Z -1.19 (u 3.95, v 12.09).
- **Fix:** start every sill box at the opening bottom + 0.01, or stop it at the skin face. The fix the beeler_5126
  export pass used works here.

**4. The E end of the front roof is 0.3–0.45 m too high.**
- **Where:** `M_Front_Roof` at u 9.45..10.25, v 8.8..10.4 (world about (-138.9, 95.6)). The model slopes there from
  h 5.68 to 5.31.
- **Evidence:** 16 returns, flat at h 5.11–5.28 (median 5.14), the same level as the vestibule roof (5.03–5.13). In
  `ptres.py` bins u 9.5 / 10.0 at v 9.0–10.0, the residuals are -0.23..-0.45. At v ≥ 11.5, the plane and the flat
  level coincide, so the vestibule bay may simply be wider (u ~9.45..11.1), with its flat roof running all the way
  back to the main wall.
- **Fix:**
  - Stop `M_Front_Roof` at u 9.45 and start `M_Vestibule_Roof` at u 9.45, at its current h 5.10 → 4.88.
  - Keep the cornice line, and add a short white flashing where the sloped roof meets the flat one.
  - This is hardly visible from the street; do it if the massing is re-run for defect 2 anyway.

**5. The E entry door should sit in a deep reveal.**
- **Where:** the door in `F_XE_skin` / `F_XE_detail` at u 11.1, v 9.85..10.75.
- **Evidence:** the `juFnj…` pano shows the door set into an opening with a deep shadowed side reveal, under a plain
  lintel. The model door is recessed only to the glass plane, with a casing proud of the wall.
- **Fix:** recess the door leaf about 0.3 m (a reveal box in the skin, `MAT_PaintedMasonry`), keeping the landing
  in front of it.

**6. The ridge apex is 0.10 m over the lidar.**
- **Where:** `M_Main_Roof` apex at v 6.17, h 9.42 (Z 8.31).
- **Evidence:** 41 ridge-band returns, p50 9.27 / max 9.32. NOTES.md already reads this as a capped ridge.
- **Fix (optional):** trim the apex to h 9.32. Alternatively, leave it: a white or brown ridge cap 0.1 m wide at
  9.32 would carry the same silhouette.

**7. Two small rooftop items on the rear flat roof are missing.**
- **Where:** `M_Rear` roof at u 2.25, v -0.3..0.0 and u 4.8, v -0.35. World about (-145.2, 86.0) and (-142.7, 86.2).
- **Evidence:** 4 returns at h 8.51–8.67, which is 0.55–0.7 m over the 7.92–8.0 membrane (vent stacks or hoods).
- **Fix:** add two small `MAT_RailSteel` or `MAT_TrimWhite` vent boxes, 0.3 × 0.3 × 0.6 m, `cm_collide = 0`.
  These are cosmetic.

**8. Assumed elevations (no fix needed, document it).**
- **What is assumed:** the rear S face's windows, doors and fire-escape geometry; the ground floors of the W and E
  walls; the W side door under the canopy; the notch's S face.
- **Evidence:** the S Neville St pano confirms the fire escape's E end and its full height. Nothing seen contradicts
  the model.
- **Fix:** state it in the manifest `note` ("rear and side ground floors typical; fire escape form assumed").

**9. Site items (landscape and integration, not this hero):**
- the utility pole at (-139.07, 101.20) with its "no parking" sign, and the overhead wires;
- the planting bed and curb along the front wall foot;
- the community-garden fence W of the house;
- the evergreen hedge E of the entry on the lower lot side.

Run `tree_hero_clash.py --hero winthrop_4638` at integration. No lidar-only cell is a tree crown over the roof.

## Notes for the export lane

- **Verify:**
  - Plain `hero.mjs verify winthrop_4638`: the gate holds, so no `--accept-iou` is needed.
  - The tolerant-IoU target miss (0.952) is the pole and wires; cite it in the manifest.
  - If defect 2 is applied, the roof footprint is unchanged, so the metrics should stay put. Re-check that
    model-only cells stay at 0.
- **Fix order:**
  1. Defects 1 and 2 (massing + facades).
  2. Defect 3 (minutes).
  3. Defect 4, while the massing is open.
  4. Defects 5–7 if time allows.
- **Re-run, in order:**
  1. `facades.py` (it re-execs the massing);
  2. `verify`, `stats`, `export`, `pack`;
  3. `renders/review/audit.py`. BURIED must stay empty, and the Z 5.09 and Z -1.19 COPLANAR lines must be gone.
- **Pack:** there are 10 materials against the ≤ 8 visual-mesh budget in SKILL.md ("one primitive per material;
  materials are never merged"). `hero.py stats` passes, but check what `model-pack.mjs` reports.
  - If it fails, fold the small users into others: `MAT_Concrete` (entry steps, chimney caps) into `MAT_TrimWhite`,
    and `MAT_DarkBronze` (sashes) into `MAT_RailSteel`.
  - Glass counts separately in some heroes; read `pack.json`.
- **Manifest:**
  - name "4638 Winthrop St.", CMU-owned (`cmu: true` per the brief);
  - `sources`: USGS 3DEP lidar (Google imagery is reference only, so it is not a source);
  - viewpoint: across Winthrop St at (-144.48, 105.97), looking S.

## Fixes after review (export pass, 2026-12-11)

Scripted in `src/massing.py` and `src/facades.py` (backups `*_preexport.py.bak`); re-run `facades.py` to rebuild.

- **Medium, W-bay raised cornice: fixed.** New massing `M_Front_Parapet` (painted masonry, u -0.77..3.60,
  v 11.45..12.08, from the roof plane up to h 5.56) and `M_Front_Parapet_Crown` (white, h 5.55..5.65, front at v 12.18).
  The front roof is split at u 3.60: `M_Front_Roof_W` stops at v 12.10 (the lidar's W third ends at 12.07), and
  `M_Front_Roof` keeps the eave at 12.35. The old 0.17 m white box over the W-bay eave is gone. The W-edge return
  (+0.17) now runs from the main block to the false front. The false front is massing, so the shadow proxy includes it.
- **Medium, front wall 0.22 m too far forward: fixed.** `FRONT.v1` and `VEST.v1` are now 11.85, with `eave_v1` still
  12.35, so the cornice overhangs 0.5 m. The N skin, glass blocks, meters, frieze and `SIGN_1` follow. On the E face,
  the landing (v 9.60..10.95), the steps' foot (11.79), the window pair and the mailbox all clear the new corner. The
  downspout moved to v 11.85 so it no longer passes through the steps.
- **Low, sill z-fighting: fixed.** Window and glass-block sills now start at the skin face and their tops are at the
  opening bottom + 0.01. `audit.py` (renders/review/audit_after_fix.txt) no longer reports any skin/detail sill
  COPLANAR lines.
- **Low, E end of the front roof too high: fixed.** The vestibule bay now starts at u 9.45 (`U_VX`). `M_Front_Roof`
  and `M_Front_Walls` stop there, and `M_Vestibule_Roof` continues the vestibule plane from u 9.45 (h 5.25) to
  11.42 (h 4.88), which matches the lidar's 5.11-5.28. The front roof slab's white trim end face is the flashing at
  the step. On the N face the vestibule soffit starts at u 9.45, and the main block's third-floor skin now runs down to
  the vestibule roof E of u 9.45.
- **Low, door set back in a deep opening: fixed.** The vestibule walls are split around a niche 0.30 m deep (v
  9.85..10.75, h -0.30..1.75), made of `M_Vestibule_Walls`, `_N`, `_Niche` and `_Lintel`, so the collider has the
  niche too. The leaf sits at the back of the niche, the skin's reveal covers its own 0.06 m, and a concrete threshold
  floors the niche.
- **Low, ridge 0.10 m high: fixed.** The main roof is capped flat at h 9.32 (v 5.97..6.36), and the rake boards follow
  the cap.
- **Low, two rooftop vents: fixed.** Two 0.3 x 0.3 m steel vent boxes up to h 8.60 on the rear roof at u 2.25 / 4.80,
  in `F_Roof_detail` (`cm_collide = 0`).
- **Low, assumed rear/side elevations: no geometry change.** The manifest note says rear and side ground floors are
  typical and the fire escape's form is assumed.
- **Low, pack budget (10 materials): no change needed.** `model-pack.mjs` regroups into 8 meshes with 10 primitives
  (10 draw calls), and pack.json is ok. No materials were folded.

Re-check: `hero.mjs verify` gives roof median 0.077 m, p95 0.192, tolerant IoU 0.9521 (gate ok). The 0.97 target is
still missed only on the pole/sign/wire cells, and there are 0 model-only cells. `hero.mjs stats` reports 2,813 tris,
shadow 196, collider 2,128, ok. Packed glb: 113.2 kB, 8 meshes / 10 primitives, 2,803 tris. Check renders are in
renders/export/.
