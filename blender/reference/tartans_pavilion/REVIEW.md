# Tartans Pavilion: independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model and changed nothing in it: the .blend was never saved. Probes ran
in Blender `-b` without `save_mainfile`:
- `renders/review/audit.py` → `audit.txt`: object audit, ground contact against the DEM, ray probes on Resnik's west
  pavilion N face.
- `renders/review/multi.py`: renders, with Resnik House and Gesling Stadium linked in read-only from their .blend files
  for context.
- `renders/review/libs.py`: a collection listing.

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `tartans_pavilion`).

Frame R as in NOTES.md (Resnik's grid, TH = −15.9°): `u = x cos + y sin` runs ESE along Resnik's bar, and
`v = −x sin + y cos` runs NNE toward the stadium. Model: `TARTANS_PAVILION` in `blender/tartans_pavilion.blend`. It has
23 mesh objects, 8,278 tris and 14 materials, built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify tartans_pavilion --ref blender/reference/tartans_pavilion/ref_masked.json` and `hero.mjs stats
  tartans_pavilion`, re-run 2026-12-03. Both match the facade pass.
- WORKBENCH renders in `renders/review/`, with Resnik and Gesling linked in:
  - `top` and `obl000`…`obl315` (`obl000` looks N from behind Resnik, so it shows only Resnik)
  - eye level: `sv_h140` and `sv_h165` (from the photosphere spot), `n_front`, `n_close_w`, `n_close_e`, `step_mid`,
    `w_entr`, `e_alcove`, `sign_resnik`, `soffit_up`, `stadium`, `roof_s`
  - `roof_low` is mis-aimed: its eye sits inside Resnik's west pavilion. Ignore it.
- Google Street View, viewed only, nothing saved or traced. User photosphere `CIHM0ogKEICAgICE24XxZw` (Jul 2015) on the
  south track (40.44278, −79.94031):
  - h140 fov 75 (the whole N face and the W entrance) and a zoom on the entrance
  - h175 fov 60 (the W entrance, the pier, and Resnik's French door with the "Tartans / PAVILION" sign)
  - h118 fov 30 (the E half of the storefront and the E end at Resnik's north wing)
- Google Maps 3D obliques: looking SSE from over the track (h165), SSW from the NE (h205, plus a zoom on the eave) and
  SW from the NE corner (h235).
- Google Maps lists "Tartans Pavilion" as **permanently closed** (Dec 2026). No imagery newer than 2015 exists at this
  spot, so the 2015 signage cannot be re-checked (low 9).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Masked verify: tolerant IoU 0.9944, roof median 0.054 m, p95 0.159 m, 0 model-only cells, `targets_missed: []`. The 3 lidar-only cells are Resnik smear and mast S3's head, as NOTES says. The vault arc and the step at u 511.3 sit on the lidar. Gesling's masts are clear of the model: S3's pole at u 498.0, v −117.4 is 1.6 m beyond the sunshade (v −119.0), and S4's head at u 529.9, v −117.1 is 1.9 m beyond the E roof edge. |
| Massing | 4 | The 3D obliques show a shallow curved vault, with its crest near the N edge and the E half's eave projecting further N than the W half's. They also show the RTU at the W end and a strip against the bar wall. All of that matches `obl135`, `obl180` and `obl225`. Wrong: the W end has no entrance recess or overhang (defect 1). There is also a 0.45 m glass band on the vault's S face (low 6). |
| N storefront | 4 | The SV h140/h118 views show framed units with deep tan jambs (3 lites wide, 5–6 high) projecting from frameless angled glass panels, a plain transom, a grey corrugated head band, grey I-section outriggers with tan end plates, and a louvred sunshade on the W half only. All of these are modelled. The 3D h205 zoom shows 3–4 sunshade bays; the model has 4. The bay count (4 W + 5 E) is consistent with the photosphere's 7+ units from the E end to mid-face, but it cannot be counted exactly. The curb strip is red-brown in SV and grey concrete in the model (low 8). |
| W entrance | 2 | The real entrance is a recess. The NW corner glass box stands at the roof edge, and the glass doors and the red-brown board pier sit ~1.3 m back under a deep cedar-board soffit, with a glass return along the corner box's S side. The model puts the doors, pier and corner glass flush at the roof edge (u 495.5), with no soffit over them (defect 1). The fascia over the doors is grey corrugated metal in SV, not tan (defect 3). |
| E end | 3 | Not visible enough in any imagery to confirm the 1.8 m alcove, the glass end wall or the steel door on the link. The model is plausible and meets Resnik's north wing at u 532.3 without a gap (`e_alcove`, `obl180`). |
| Roofs | 4 | Standing seams across the vault at 0.55 m, a grey fascia, the RTU with louvres and the duct all match the 3D top-downs. The glazed W strip along the bar wall stays an unresolved assumption (NOTES). |
| Ground contact | 5 | `audit.txt`: the DEM along the glass line is 16.93–17.04 and the sill is 17.25, so the storefront stands on a 0.21–0.32 m curb, as in SV. Curbs run down to 16.5 or lower. The doors start at DEM + 0.05 (16.98) and the link door at DEM + 0.02. Nothing floats and nothing is buried. |
| Model quality | 4 | 8,278 / 60k tris. SHADOW 258 / 3,000, COLLIDER 6,424 / 16,000. Glass naming is ok. Every massing volume is closed with positive volume. Every `*_detail` object and every `SIGN_` has `cm_collide = 0`. Non-manifold edges are only on the open detail strips and the signs, which is intended. Minor problems: coplanar curb tops overlap at u 495.6 and u 511.3 (low 7), and 14 materials is a lot for an 8 k-tri pavilion (low 5). |
| Signage | 2 | The wording is correct for 2015 ("Tartans", "PAVILION", "Tartans"), the text goes in `text`, and the plates are plain panels. But SIGN_1 and SIGN_2 use near-black `MAT_SignPanel` and are meant to be styled `background: none`, so in the app they will read as two black slabs on Resnik's buff wall (`sv_h165`, `sign_resnik`; defect 2). SIGN_3's colours are wrong (defect 3). |
| Junction with neighbours | 4 | The body runs 0.4 m into Resnik's west pavilion (its walls rise to 30.45, so the end cap is hidden), 0.1 m into the bar and 0.1 m into the north wing. Resnik has no geometry in the pavilion's volume (ray probe: nothing between u 493 and 532.15 at z 18.5). Materials match the stadium: `MAT_MetalRoof` uses Gesling's press-box roof value and `MAT_SteelGalv` its mast value. |

## Lidar metrics

`hero.mjs verify tartans_pavilion --ref …/ref_masked.json` (re-run 2026-12-03, unchanged from the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.054 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.159 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.054 m | |
| iou_lidar (raw) | 0.9328 | |
| iou_lidar_tolerant | **0.9944** | ≥ 0.97 ✔ |
| cells lidar-only > 1 m | 3 (Resnik W pavilion smear at (438, −256), (439, −256); mast S3 head at (445, −247)) | |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z | 23.1 (RTU) | |

The worst roof cells (model 0.15–0.2 m above the DSM at x 456–474, y −264…−269) lie on the S slope of the vault, next to
the gutter strip. That is within the arc-fit rms plus the seam height. No waiver is needed. Unmasked `ref.json` fails on
Resnik alone, so the export pass must keep `--ref ref_masked.json`.

## Prioritized defects

### HIGH

None. The model is faithful in scale, roof and storefront. The two defects below are visible at the main entrance.

### MEDIUM

**1. The W entrance is flush with the roof edge. In reality it is recessed about 1.3 m under a deep cedar soffit.**
- **Where:**
  - `facades.py` WEST FACE block: `UF = U_W` (495.6). The doors are at `UF − 0.10` (u 495.50, v −124.75…−122.85). The
    corner glass is at u 495.54 (v −122.85…−120.65). The red pier `PIER_O = UF − 0.35` runs over v −126.6…−124.80, and
    the tan fascia and SIGN_3 sit at u 495.46–495.6.
  - `massing.py`: the `M_Vault_W` end cap at u 495.6 is `MAT_Glass` from 16.3 to the arc. The `wf.prof` end fascia
    drops to `Z_HEAD + 0.1` = 20.65 directly over the door fascia.
  - World: about (443.4, −254.3) for the doors.
  - Renders: `w_entr.png`, `sv_h140.png`, `sv_h165.png`.
- **Evidence:**
  - SV h140 (entrance zoom) and h175 show the NW corner as a full-height glass box standing out at the roof line. A
    glass return panel faces S along the box's south side. The pair of aluminium glass doors and the red-brown
    horizontal-board pier are set well back.
  - Over the doors and pier, a wide cedar-board soffit runs from the door head (about 2.4 m above the doors' sill) out to
    the grey roof fascia. That soffit is the dominant feature of the entrance, and the model has none of it.
  - The lidar roof edge recedes from u 495.2–495.5 (v −121) to 496.0 (v −125) and 496.5 (v −129), as NOTES says. The
    wall under it must therefore be behind the edge, not on it.
- **Fix:**
  1. **massing.py:**
     - Split `M_Vault_W` at `UF_IN = U_W + 1.3` (≈ 496.9; take the depth from SV h175, where the soffit reads about 2×
       the pier's width).
     - Make `M_Vault_W` an `arc_slab` over `[UF_IN, U_MID]` with full depth.
     - Add `M_Corner_NW`: an `arc_slab` over `[U_W, UF_IN]` for v `V_DOOR1 (−122.85)` … `V_WALL_W`, wall `MAT_Glass`.
     - Add `M_Eave_Entry`: an `arc_slab` over `[U_W, UF_IN]` for v `V_VAULT_S` … `V_DOOR1`, with its bottom at about
       20.5 (or `arc(v) − 0.9`), underside `MAT_WoodCladding` and top `MAT_MetalRoof`.
     - This leaves the roof surface unchanged, so verify will not move. South of v −126.6 the new eave is inside
       Resnik's west pavilion, so its bottom face there is hidden.
  2. **facades.py WEST FACE:**
     - Move the doors, door frames, handles, transom, fascia, `SIGN_3` and the pier's outer face to `UF_IN` (the pier
       then spans `UF_IN − 0.35` … `UF_IN`).
     - Keep the corner glass on the W face at u 495.54 (v −122.85…−120.65).
     - Add a glass return along v −122.85 from u 495.54 to `UF_IN` (sill to `Z_HEAD`), on a curb.
     - Shorten the `wf.prof` end fascia to the corner box (v −122.85…`V_EDGE_W`). Over the recess the roof edge is the
       eave's own grey fascia: add `rf.prof` along u 495.58 from v −126.6 to −122.85, `soffit − 0.05` … `arc + 0.04`.
  3. Re-run `facades.py`, verify (same `--ref`) and stats, then render `w_entr` / `sv_h165` again.

**2. SIGN_1 and SIGN_2 will show as black slabs on Resnik's buff wall.**
- **Where:**
  - `SIGN_1` (u 489.85–492.75, v −126.39…−126.36, z 21.00–21.56) and `SIGN_2` (u 490.35–492.25,
    v −126.385…−126.365, z 20.75–20.93) are built by `facades.py` `sign(...)` with material `MAT_SignPanel`
    (0.10, 0.10, 0.11).
  - NOTES suggests `background: none` for both in `data/signs.json`. With that style the runtime (`src/render/text.ts`)
    draws letters only, and the plate's own material stays visible.
  - Renders: `sign_resnik.png` and `sv_h165.png` both show the dark plate over the French door.
- **Evidence:**
  - SV h175: red script "Tartans" (white outline) is applied directly to the buff brick, and "PAVILION" is cut into the
    cast-stone lintel band over the white French door. Neither has a dark backing.
  - Resnik's own "Café" sign avoids this problem by using the fascia's metal for its plate.
  - Ray probe (`audit.txt`): the wall skin is at v −126.45 and Resnik's bands at −126.39 / −126.31. SIGN_1's lower
    part (z 21.00–21.30) therefore hangs 0.06 m off the brick, with an open back.
- **Fix:**
  - Give `SIGN_1` `MAT_BuffBrick` and `SIGN_2` `MAT_CastStone` (pass `m=` to `sign()`). Both are already in this hero
    with Resnik's values.
  - Deepen SIGN_1 to v −126.45…−126.36, so it closes on the brick.
  - At integrate, keep `background: none` for both. Use `effect: "carved"` for SIGN_2 and `#c41e2a` serif for SIGN_1.
    A white outline is not supported by `text.ts`; leave it out rather than faking it.

**3. The W door fascia and SIGN_3 have the wrong material and colours.**
- **Where:**
  - `facades.py`: `wf.rbox(UF − 0.12, UF, V_DOOR0 − 0.05, V_DOOR1 + 0.05, Z_FASC0, Z_HEAD + 0.1, BEIGE)`.
  - `SIGN_3` (u 495.46–495.48, v −124.50…−123.10, z 19.98–20.48). Its suggested style has background `#c8b48c` and
    brown letters `#6b3a22`.
- **Evidence:** SV h140 entrance zoom. The panel over the doors is **grey corrugated metal**, the same as the N head band.
  "Tartans" is in light wood-tone script letters (cut-out, raised), not brown on tan.
- **Fix:**
  - Make the fascia `METAL` (`MAT_MetalPanel`) and add 2–3 rib strips, as on the head band.
  - Give `SIGN_3` `MAT_MetalPanel`.
  - At integrate, style it `{"font": "serif", "colour": "#b98d5a", "background": "none", "align": "center",
    "effect": "raised"}`.
  - The fascia moves with defect 1.

### LOW

**4. The E half soffit may be grey metal, not cedar.**
- **Where:** `M_Eave_E` underside, `MAT_WoodCladding`, u 511.3–530.6 (world about (462–477, −254…−258), z ≈ 21.2).
- **Evidence:** In SV h118/h140 the E half's underside reads dark grey with ribs, and the outriggers show against it. Only
  the W entrance soffit is clearly cedar. Shadow may explain the grey, so this is unconfirmed.
- **Fix:** Leave it unless better imagery turns up. If changed, use `MAT_MetalPanel` on the E eave bottom only.

**5. 14 materials for an 8 k-tri pavilion (14 main-pass draws after pack).**
- **Where:** `MAT_MetalPanelDark` is only the link door. `MAT_CastStone` is only the link coping (it is also SIGN_2's
  new material under defect 2). `MAT_SteelGalv` (0.66) and `MAT_MetalPanel` (0.60) are near-identical greys.
- **Fix:**
  - Fold the link door into `MAT_MetalPanel`.
  - Fold the outriggers and sunshade rails (`MAT_SteelGalv`) into `MAT_MetalPanel` only if the stadium match is not
    needed. Keep `MAT_SteelGalv` if Gesling's masts should match exactly.
  - Fold the coping into `MAT_Concrete` if SIGN_2 does not take `MAT_CastStone`.

**6. A 0.45 m dark-glass band on the vault's S face above the bar-wall strip.**
- **Where:** `M_Vault_W` / `M_Vault_E` S side strips at v −131.3. They are material index 0 (`MAT_Glass`) from the strip
  top 19.6 up to `arc(−131.3)` = 20.05, along u 495.6–530.6. They are visible from Resnik's windows and from the air
  (`roof_s.png`, `top.png`).
- **Fix:** In `massing.py` `arc_slab`, give the v0 side strip the top material (`MAT_MetalRoof`). Alternatively add a
  0.05 m metal flashing from 19.6 to the arc in `facades.py`.

**7. Coplanar curb tops at the corners (small z-fighting).**
- **Where:**
  - The W-run curb (`run(...)`, top 17.25) overlaps the W-face curb (`wf.rbox(UF − 0.15, UF + 0.02, …)`) at u 495.6–495.62,
    v −120.67…−120.5.
  - The step curb (`sf.rbox(U_MID − 0.15, U_MID + 0.02, …)`) overlaps the W and E run curbs at u 511.15–511.32.
- **Fix:** Stop the W-face curb at `UF`, and the step curb's u range at `U_MID − 0.15` … `U_MID`. Alternatively drop one
  curb top 1 cm.

**8. The curb strip colour.**
- **Where:** `F_Storefront_N` curb (`MAT_Concrete`) along the N face.
- **Evidence:** SV h140/h175 show a thin red-brown edging (brick or timber) at the base of the glass on the bank top.
- **Fix:** Optional. Give the curb's top 0.1 m a `MAT_WoodRedBrown` cap, or leave it.

**9. Sign wording is from 2015 only.**
- **Evidence:** Google Maps lists Tartans Pavilion as permanently closed, and the only imagery here is the Jul 2015
  photosphere. The "Tartans" lettering may since have come down.
- **Fix:** Keep the signs, with the 2015 source and the closure noted in the `data/signs.json` `source` fields at
  integrate.

## Notes for export / integrate

- Verify must keep `--ref blender/reference/tartans_pavilion/ref_masked.json`. Defects 1–3 do not change the roof
  surface, so the metrics should not move. Re-run verify anyway.
- After integrate, update the Resnik manifest's `iouWaiver` text, which still calls this pavilion "a separate
  procedural building". That is a shared file, so it is the integrator's job.
- Then run the tree clash fix from the task notes (`tree_hero_clash.py --hero tartans_pavilion --fix`,
  `build_landscape.py`).

## Fixes after review

Export pass, 2026-12-03. `src/massing.py` and `src/facades.py` re-run headless (`facades.py` re-execs the massing);
pre-fix copies are `src/massing_prefix.py.bak` and `src/facades_prefix.py.bak`. Renders after the fix (Resnik and
Gesling linked in, render lock held): `renders/fix/` (`w_entr`, `w_recess`, `w_nw`, `sign_resnik`, `sv_h165`, `roof_s`).

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | W entrance flush with the roof edge | `massing.py`: `M_Vault_W` now spans `[UF_IN, U_MID]` (`UF_IN = U_W + 1.3` = 496.9). New `M_Corner_NW` (glass box, `[U_W, UF_IN]`, v −122.85…`V_WALL_W`, glass walls incl. its south side), `M_Eave_Entry` (`[U_W, UF_IN]`, v −126.6…−122.85, bottom 20.6, cedar underside, roof top) and `M_Vault_SW` (`[U_W, UF_IN]`, v `V_VAULT_S`…−126.6, full height against Resnik, buff-brick walls, so no pocket opens beside the pier). Roof surface unchanged. `facades.py`: doors, frames, handles, transom, fascia, SIGN_3 and the pier moved to `UF_IN`; corner glass kept at u 495.54 plus a glass return along v −122.85 to `UF_IN` on a curb, with corner posts and a head band; cedar battens under the soffit; end fascia shortened to v −122.85…`V_EDGE_W`; new grey eave fascia (`rf.prof`) along u 495.58 for v −126.6…−122.85. |
| 2 (medium) | SIGN_1 / SIGN_2 black slabs on Resnik | `sign()` takes a material: SIGN_1 `MAT_BuffBrick`, deepened to v −126.45…−126.36 (closed on the brick); SIGN_2 `MAT_CastStone`. Styles for `data/signs.json` (background none, SIGN_2 carved, no outline) are in NOTES.md and the manifest note. |
| 3 (medium) | Door fascia / SIGN_3 colours | Fascia is `MAT_MetalPanel` with 2 rib strips, at the recessed door plane; SIGN_3 plate `MAT_MetalPanel`; style `{serif, #b98d5a, background none, center, raised}` in NOTES.md and the manifest note. |
| 4 (low) | E eave underside maybe grey | Left as cedar (unconfirmed, per the review). |
| 5 (low) | 14 materials | Link door folded into `MAT_MetalPanel`; `MAT_MetalPanelDark` and `MAT_SignPanel` removed. `MAT_CastStone` kept (SIGN_2), `MAT_SteelGalv` kept (matches Gesling's masts). 12 materials, 12 primitives. |
| 6 (low) | Glass band on the vault's S face | `arc_slab` gives the south (v0) side strip the top material by default (`side0`), so it is `MAT_MetalRoof`. |
| 7 (low) | Coplanar curb tops | W-face curb stops at `UF`; step curb is u `U_MID − 0.15`…`U_MID`, v from `V_GLASS_W + 0.15`; the new return curb abuts both. No overlaps left. |
| 8 (low) | Curb colour | New `curb()` helper: concrete up to sill − 0.1, then a 0.1 m `MAT_WoodRedBrown` edging, on every storefront / corner / end curb. |
| 9 (low) | 2015-only sign wording | Signs kept; the 2015 source and the Google Maps closure go in the `data/signs.json` source fields at integrate (manifest note). |

Box UVs (1 unit = 1 m) are re-applied to every mesh by `facades.py`.

After the fixes:
- `hero.mjs verify --ref ref_masked.json`: `iou_lidar_tolerant` 0.9944, roof median 0.054 m, p95 0.159 m, 0 model-only
  cells, 3 lidar-only cells (same as before; raw IoU 0.9346, was 0.9328).
- `hero.mjs stats`: 8,782 tris, 12 materials, glass naming ok, SHADOW 338 / 3,000, COLLIDER 6,638 / 16,000, no collapse.
- `hero.mjs export` + `pack --glass-id`: `public/models/tartans_pavilion.glb`, 309.3 kB, 8 meshes / 12 primitives,
  8,752 tris, `pack.json` ok.
- Manifest `data/heroes/tartans_pavilion.json` written: no `hideProcedural`, 3 viewpoints, integrate reminders in `note`.
