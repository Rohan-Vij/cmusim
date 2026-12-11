# 4626 Henry St.: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it. Every probe and render ran from
read-only scripts in Blender `-b`, with no `save_mainfile`. The scripts are in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification, and raw-point
  fits per roof region. Adapted from the henry_4618 review. Output goes to `audit.txt` and `lidar_only.json`.
- `probe_se.py`: the raw points in the SE corner (u 5.4..7.8, v 1.8..5.2) against the first model surface hit from above.
- `door_probe.py`: the N-facing door faces (leaf, glass, surround) with the plane each sits in.
- `multi.py`: WORKBENCH renders. REF is hidden except the terrain and `REF_neighbors`; pass `nonb` to hide the neighbours.
  Cameras are set in grid G. The `sv_*` views match the Street View panos: G heading = Google heading + 5.31, and
  Google's `fov` / `y` value is the vertical field of view.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `henry_4626`).

Frame: grid G from NOTES.md: origin (−186.85, 138.495), rotated +5.31°. +u = E (toward the side drive), +v = N (toward
Henry St), h = Z − 4.92. The model is `HENRY_4626` in `blender/henry_4626.blend`, built by `src/massing.py` and
`src/facades.py`. It has 27 mesh objects, 3,320 tris, 8 materials and 1 sign (`SIGN_1`, a `(...)` note).

Evidence used:
- `hero.mjs verify henry_4626 --accept-iou "<verify.json reason>"` and `hero.mjs stats henry_4626`, both re-run. The
  results are identical to the facade pass.
- `audit.py`:
  - 11 massing volumes, 0 non-manifold edges, all with positive volume;
  - BURIED (glass whose bottom is more than 0.15 m below the DEM 0.6 m outside it) is empty;
  - no degenerate faces;
  - a coplanar scan (5 mm tolerance);
  - a re-run of verify's masks that sorts every lidar-only cell;
  - raw lidar points ray-cast onto the model, per roof region.
- WORKBENCH renders in `renders/review/`:
  - `top`, and 8 obliques `obl000`…`obl315` (28 m out, 34 m up);
  - eye-level views: `pano_w`, `pano_e`, `head`, `porch`, `door`, `slot`, `rear`, `rear_se`, `drive`, `drive2`,
    `fire`, `fire2`;
  - aerial close-ups: `slot_top` and `se_top`;
  - Street View matches: `sv_e` and `sv_e2` (pano `-NSu…`) and `sv_w` (pano `DBf…`).
- Google Maps, Dec 2026. Viewed only; nothing was saved or traced.
  - The satellite top-down.
  - Street View, Nov 2024:
    - pano `-NSu1lFE6f9-vtjBwWTVTQ` (NE, E of the drive): heading 205 at pitch 15 / fov 40, heading 205 at pitch 30 /
      fov 30, and heading 222 at pitch 0 / fov 35;
    - pano `DBfMFdrAXkvGN0kowlfNSg` (in front of the W end): heading 165 at pitch 0 / fov 50, and heading 160 at
      pitch 25 / fov 60.
  - The 3D oblique URL would not load at this zoom, so the massing comparison uses the top-down, the lidar and the
    street panos. The rear is hidden by trees in every Google view.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | **Raw points against the model** (`audit.py` RAWFIT, median / median abs): front slope −0.010 / 0.028 m (189 pts), back rise +0.002 / 0.038, flat main 0.000 / 0.032, flat rear +0.005 / 0.026, dormer +0.033 / 0.041, ell W −0.003 / 0.027, ell E +0.016 / 0.033 (inliers), deck −0.02 (inliers), porch roof −0.011 (inliers; the rest is tree). **Walls:** front returns v p10/50/90 = 12.11 / 12.24 / 12.31 against the massing at 12.25; E returns u 6.69 / 6.82 / 7.07 against 6.85. **Chimney tops:** inlier median −0.10 / −0.07, so the caps are about 0.1 m high, which is negligible. **The SE-corner roof is 0.35 m too high** (median −0.354, 17 of 19 points below the model; defect 2). **Verify:** roof median 0.105, p95 0.173, 0 model-only cells. Verify compares only 18 cells because tree masking removes the rest, so the raw-point fits above are the stronger evidence. |
| Massing | 4 | Lidar and the Google top-down agree: a full-width front slope with one gabled dormer centred at u ≈ 3.3, two E-side chimneys, a flat rear roof with a light box on it, a lower shed ell and a flat notch, and a full-width porch. The SE-corner lower roof is the one volume that is off (defect 2). The W party wall abuts the neighbour directly, as the top-down and the W pano show. |
| Front (Henry St) | 4 | `sv_w` and `sv_e` match the panos: three hooded upper sashes, the bracketed cream cornice with frieze, the W-bay double door with transom and dark surround, two tall ground sashes, and the gabled dormer. On the porch: the square columns on brick pedestals with stone caps, dark balustrades between the pedestals on the floor, the W-bay steps and the brick skirt. The heights check out on the head-on pano: from the same wall plane, the ratio of door-plus-transom to window height is 1.43 in the photo and 1.39 in the model, and the pedestal top sits about 0.7 m above the door sill (0.68 in the model). The porch entablature is simpler than the real one, which has big scroll brackets over each column and a moulded cornice, but it reads correctly. |
| E wall & fire escape | 3 | The parapet stepping with the roof line, the white downpipe at the NE corner, the ground sash near the front, the meter bank, the tall boarded opening and the black fire escape (low landing, stair rising N, top landing, drop ladder) are all there. However, the fire escape's top landing is about 0.5–1 m too low against the parapet in the pitch-15 and pitch-30 panos (defect 4). Also missing: the second ground window behind the boarded opening, the white pipes, the stone base course, and a small rear stoop with a rail near the SE corner (defect 6). |
| Rear (S) | 3 | Hidden by trees in every view. The ell S face (2×2 sashes), the ell E face and the deck block are **assumptions**, as NOTES.md says. They are plausible and consistent with the lidar volumes. |
| Roofs | 4 | Dark-grey front slope and membrane flats, the dormer with grey cheeks and a white pediment face, corbelled chimney tops with caps and flue tiles, a roof box and a vent. All agree with the top-down and the panos. There is also a small brick stub with a cap above the cornice at the front-E corner, seen in the pitch-30 pano at about the cornice return; it may be the front end of the E parapet. It is not modelled distinctly (defect 7). |
| Ground contact | 5 | BURIED is empty. Skins are buried 0.3–1.0 m. The porch skirt and pedestals are 0.18–0.42 m into the DEM. The meters sit at grade (bottom 0.0 to −0.07 against the DEM). The door sill is at the porch floor (h 0.70). The steps run 4 × 0.207 m down to the walk, ending at v 15.39. The drop ladder ends at h 2.30. |
| Model quality (web) | 4 | 3,320 / 60k tris. Glass naming is ok (`MAT_GlassDark`, double-sided). SHADOW 144 / 3,000, COLLIDER 1,996 / 16,000. The massing is closed. Detail objects and `SIGN_1` have `cm_collide = 0`; `SIGN_1` is a 10-tri panel with a `(...)` note. All 8 materials are in use, which is the pack cap. Problems: the window-head hood undersides are coplanar with the reveal soffits, and the door glass sits only 5 mm in front of the leaf (defect 3). |
| Context / seams in the sim | 2 | The procedural W neighbour way/543159704 has an OSM E wall at u −2.04, while the real building and the lidar run to u −0.05. That leaves a **2 m slot open to the sky** next to the house, with this hero's bare massing W wall exposed in it (defect 1). |

## Lidar metrics

`hero.mjs verify henry_4626 --accept-iou "<reason in verify.json>"`, re-run 2026-12-11. The results are unchanged:

| Metric | Value | Target |
|---|---|---|
| cells_compared | 18 | (trees mask most of the roof; see RAWFIT) |
| roof_residual_median_abs | 0.105 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.173 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.098 m | DSM max-surface bias |
| iou_lidar (raw) | 0.277 | |
| iou_lidar_tolerant | **0.4069** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.708 | the OSM outline is too narrow and short and has no porch |
| cells lidar-only > 1 m | 242 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max_in_footprint | 15.81 (flue tile) / 18.68 (tree canopy) | |

My own classification of the 242 lidar-only cells (`audit.py`, `lidar_only.json`). All are in the 6 m ring and none is
inside the OSM outline.

| Class | Cells | What it is |
|---|---|---|
| multi-return, spread > 1.5 m | 142 | the street-tree crown over the front yard, the trees S/SW of the ell, the tree over the drive |
| neighbour way/543159704 | 57 | the W block inside its OSM ring |
| solid > 4 m | 36 | 8 at u −1.2…−2.0, v 3.7…13.7, flat h 11.1–11.5: **the same W neighbour, between its OSM E wall (u −2.04) and the party wall** (defect 1). 9 at u −1.9…−5.3, v −1…2.7, h 7.5–8.7: the neighbour's lower rear part, S of its OSM ring. 7 at u 10.2–11.3, v 12.5–15.5, h 4.1–4.7: the porch of 4628 Henry, across the drive (4628 has no OSM building). The rest are crown edges (u 6.4–9.9 at v −5…+0.6 and v 6.7–7.7; u −1.9 and 0.7 at v 13.7–19.5). |
| low < 4 m | 5 | shrubs E of the porch and in the 4628 front yard |
| DSM only | 2 | interpolation |

None of these cells is 4626 structure. **The waiver in verify.json is fair.** It agrees with the builder's count
(68 / 167 / 11 / 1, split slightly differently).

**`hideProcedural` stays empty.** way/543159704 is a separate house: the W pano shows a white clapboard building with a
second-floor bay and its own porch. Hiding it is not an option. Close the slot instead (defect 1).

## Prioritized defects

### HIGH

**1. A 2 m slot between the hero and the procedural W neighbour way/543159704, open to the sky.**
- **Where:**
  - The hero's W wall is at u −0.05 (`M_Main`, `M_MainRear` and `M_RearEll` W faces; `M_Cornice` and `M_PorchRoof` W
    ends). This face has no skin: it is the bare massing `MAT_BrickRed`.
  - way/543159704's OSM E wall, which stays procedural, is at u −2.04 over v 1.54…15.89.
  - In world coordinates the slot runs from about (−189.0, 139.8)/(−187.0, 140.0) to (−190.2, 152.3)/(−188.2, 152.4).
- **Evidence:**
  - The lidar map in strip u −2…0 shows the neighbour's flat roof at h 11.3–11.6 over v 3.7…13.8, running up to the
    party wall. Its lower rear part is at h 7.8 over v −1…3.5 (u ≤ −1.5).
  - Street View `DBf…` (heading 160/165) shows the white clapboard neighbour hard against the hero's W wall, with no gap.
  - The top-down shows the neighbour's cream roof touching 4626's roof.
  - `slot.png`, from Henry St: a dark full-height alley opens beside the W porch end, and the bare W wall is visible in it.
    `slot_top.png` shows the exposed W wall along the whole house.
  - The procedural neighbour is about 12.2 m tall (its OSM `top` is 17.1), so the slot is deep.
- **Fix:** `data/overrides.json` cannot move an outline, and lanes must not edit it anyway. So close the slot in the
  model, as the henry_4618 export did with `M_PartyWall_Fill`.
  - In `massing.py`, add `M_WestFill` (in `HENRY_4626_MASSING`), a closed prism from u −2.04 to u −0.05 made of two
    parts:
    - v 3.7…14.0, flat top at h 11.45 (Z 16.37);
    - v 1.54…3.7, flat top at h 7.8 (Z 12.72).
  - Base at Z 4.43 (`Z_BASE`).
  - Material: `MAT_TrimWhite` for the walls (the neighbour is white/cream clapboard) and `MAT_RoofMembraneDark` for the
    top. Add no 9th material.
  - The front face at v 14.0 can stay plain. The neighbour's own porch and bay (v 14–16) belong to the procedural
    building.
  - **Lidar effect:** these cells are lidar-only today (neighbour, flat 11.4 / 7.8), so `cells_model_only_beyond_1m`
    stays 0 and the tolerant IoU rises. Re-run verify, and update the waiver text: the neighbour count drops by about
    65 cells.
  - If the integrate step ever fixes the neighbour's outline, the filler is simply hidden inside it.

### MEDIUM

**2. The SE-corner lower roof (`M_SECorner`) is 0.27–0.57 m too high.**
- **Where:** `M_SECorner`, u 5.70…6.85, v 2.20…4.70. It goes from world (−181.38, 141.21) at its SW top corner to
  (−180.46, 143.81) at its NE top corner. Its roof is h 8.21 (S) → 9.06 (N): Z 13.13 → 13.98.
- **Evidence:** `probe_se.py` lists 20 roof returns at u 5.76–6.75, v 2.37–4.48, all hitting `M_SECorner` or the E
  coping from above. They sit 0.30–0.66 m below the model. The fit is:
  - robust lstsq: **h = 6.634 + 0.458·v**, which gives 7.64 at v 2.2 and 8.79 at v 4.7;
  - with u included: h = 5.48 + 0.187u + 0.457v, median |res| 0.035.
  - RAWFIT for the region: median −0.354, with only 2 of 19 points within 0.3 m.
  - The NOTES.md plane (7.458 + 0.340v) does not match these points; it probably took in flat-roof edge returns at
    u 5.7–5.9. Points at u 5.74–5.90 are mixed: high ones at h 9.2–9.5 and low ones at 7.6–8.7. That puts the step
    between the flat roof and this roof at about u 5.8–5.9, against 5.70 in the model; moving it is optional.
- **Fix:** in `massing.py`, set the `M_SECorner` roof to h 7.64 at v 2.20 → 8.79 at v 4.70 (Z 12.56 → 13.71). Then:
  - re-derive the E-skin parapet and coping over this span (`F_East_skin`, and the `F_East_detail` coping, which follows
    the roof line);
  - re-derive the dark coping on the S edge (`F_Roof_detail`);
  - the step in the main block's E face above this roof gets about 0.3–0.6 m taller, so check that `M_MainRear`'s E face
    (u 5.70) is still skinned down to the new roof line.
  - Re-run verify.

### LOW

**3. Coplanar faces at the window and door heads, and door glass 5 mm in front of the leaf.**
- **Where** (`audit.txt` COPLANAR, `door_probe.py`):
  - The window-hood underside (`MAT_RoofShingle`) and the reveal soffit (`MAT_BrickRed`) share one Z and overlap by
    0.08 m:
    - `F_Front_skin`, Z 8.22 (the two ground sashes, h 3.30; 5 hits);
    - `F_East_skin`, Z 8.22 (the ground sash at v 9.5);
    - `F_Ell_S_skin` and `F_Ell_E_skin`, Z 8.12.
  - The door-surround soffit (`MAT_TrimDark`) is coplanar with the brick reveal at Z 8.20, over u 0.7–2.06.
  - The door glass (`F_Front_detail`, v 12.285, u 0.84–1.26 / 1.50–1.92, h 1.65–2.70) sits 5 mm in front of the leaf
    (`F_Front_skin` `MAT_TrimDark`, v 12.28). That will flicker in WebGL at a distance.
- **Fix:** in `facades.py`:
  - drop the reveal-soffit face wherever a hood or surround is added, or raise the reveal soffit 3 mm;
  - recess the door glass 20 mm behind the leaf (v 12.26) and leave the leaf face as the rails and stiles. This is a
    real recessed panel, so no new material is needed.

**4. The fire escape's top landing is about 0.5–1 m too low (estimated).**
- **Where:** `F_FireEscape` (cm_collide 0). The top landing is at h 7.25 (Z 12.17), over v 4.40…5.65 and u 6.94…7.70.
  The lower landing is at h 4.62.
- **Evidence:**
  - In the `-NSu…` pano at pitch 15 and 30, the top landing's rail top almost reaches the E parapet top. Its deck sits
    about 1.5 m above the head of the E-wall second-floor window below it, which puts the deck at h ≈ 7.9 ± 0.4.
  - In `sv_e.png` from the same spot, the model's rail top is well below the parapet.
  - The lidar cannot settle this: the steel grating lets returns through, and canopy covers it. The lower-landing returns
    (u 7.0–7.4, h 4.8–6.0) fit the model.
  - In the pano, the E-wall second-floor window is under the top landing (v ≈ 5). The model puts it at v 3.4 on the lower
    landing.
- **Fix:** optional. Raise the top landing to about h 7.9 (Z 12.8), lengthen the stair (about 15 treads), and move the
  second-floor E sash to v ≈ 5.0 under it. Keep the lower landing.

**5. Chimney caps about 0.1 m high.** The inlier returns on `M_Chimney_S` and `M_Chimney_N` are 0.07–0.10 m under the
cap tops (`F_Roofs`, Z 15.63). No fix is needed; this is within lidar spread.

**6. Missing E-wall and rear details (optional).**
- In the `-NSu…` pano (heading 222), going back from the front: the front ground window, then a bank of four electric
  meters on a white board, the tall pink boarded opening, two white pipes at grade, a **second ground window**, and a
  small **rear stoop with a rail** near the SE corner. The model has the first window, the meters, the boarded opening
  and conduit, but not the second window, the pipes or the stoop.
- There is also a rough stone / parged base course about 0.5 m high along the E wall.
- **Fix:** add a sash at about v 1.5–2.0 on `F_East_skin` or `F_Ell_E_skin` at ground-floor height, and add 2
  `MAT_TrimWhite` pipes. The stoop is optional.

**7. The front-E corner stub (optional).** The pitch-30 pano shows a small capped brick stub just above the cornice
return at the front-E corner, at about u 6.6–6.85, v 11.6–12.3, top about 0.5 m above the cornice. It is probably the
front end of the stepped E parapet. The model's parapet ends 0.14 m above the front slope. If it is added, make it a
0.25 × 0.6 m `MAT_BrickRed` pier with a `MAT_Concrete` cap, to h ≈ 8.2.

**8. Assumed or unverified parts.** No change; note them in the manifest:
- the rear S and E faces of the ell and deck block, and their openings;
- whether the floors under the deck flat (h 7.05) are enclosed;
- the E-wall positions along v (±0.5 m);
- the house-number plaque text (unreadable, so it stays a note);
- the door surround is dark teal-grey in reality but modelled in `MAT_TrimDark` (material cap);
- the porch roof falls 0.31 m to the E. This is from the lidar (median |res| 0.05), so keep it.

**9. Site items (not this hero).**
- The large street tree stands right in front of the W porch bay and the steps. Its crown is the 142 multi-return
  cells. At integration, run `tree_hero_clash.py --hero henry_4626`; expect a crown edit, not a removal.
- 4628 Henry (teal siding, E of the drive) has no OSM building. Its porch returns are the u 10–11 cells. That is a
  procedural / OSM gap, out of scope here.

## Notes for the export lane

- **Verify gate:** keep `--accept-iou`. After defect 1, recount and update the reason: the W-neighbour cells inside
  u −2.04…−0.05 become model cells.
- **Fix order:**
  - Defect 1 in `massing.py` (needed).
  - Defect 2 in `massing.py`, plus the parapet and coping that follow it in `facades.py`.
  - Defect 3 in `facades.py` (cheap).
  - Then, optionally, 4, 6 and 7.
- **Re-run after the fixes:**
  - `facades.py` (it re-execs the massing);
  - `verify --accept-iou …`, `stats`, `export` and `pack`;
  - `renders/review/audit.py`: BURIED must stay empty, the massing closed, and the SE-corner RAWFIT median within
    ±0.1 m;
  - `renders/review/probe_se.py`;
  - `multi.py <abs outdir> slot slot_top se_top sv_e sv_w`, inside the render lock. Pass an absolute output directory.
- **Budgets:** plenty of room (3.3k / 60k tris). Do not add a 9th material.
- **Manifest:**
  - `hideProcedural` stays [];
  - `sources`: USGS 3DEP 2024 QL1 and Street View Nov 2024, as in NOTES.md;
  - viewpoints:
    - the head-on pano spot `DBf…`, world (−188.73, 161.22), looking S (about 165°);
    - the NE pano spot `-NSu…`, world (−178.70, 162.15), looking SSW (about 210°).

## Fixes after review (export pass, 2026-12-11)

All the fixes are scripted: `src/massing.py` and `src/facades.py`. Re-run with
`blender -b blender/henry_4626.blend --python blender/reference/henry_4626/src/facades.py`, which re-execs the massing,
rebuilds the facades, box-UVs every mesh, verifies and saves.

- **1 (high), fixed.** `M_WestFill` (u −2.04…−0.05, v 3.7…14.0, flat top h 11.45 / Z 16.37) and `M_WestFillRear`
  (v 1.54…3.7, h 7.8 / Z 12.72) are in `HENRY_4626_MASSING`, base Z 4.43. They have `MAT_TrimWhite` walls and a
  `MAT_RoofMembraneDark` top, with no new material. The slot to the procedural W neighbour is closed. The fill also
  hides the coincident W ends of `M_Main` / `M_Cornice` / `M_PorchRoof` up to v 14.0. `hideProcedural` stays `[]`.
- **2 (medium), fixed.** `se_h` is now the review's fit, h = 6.634 + 0.458·v (7.64 at v 2.2 to 8.79 at v 4.7). The
  E skin, the parapet coping and the S-edge coping follow it. The parapet now steps up vertically at v 4.70 (`SE_STEP`):
  before, it ramped to the kink and left massing showing above the skin. `M_Chimney_S` starts at v 4.70, on the step,
  so it doesn't overhang the lowered roof. `probe_se.py` re-run (`renders/review/probe_se_after_fix.txt`): 24 returns on
  `M_SECorner` and the E coping, median −0.015 m, median |res| 0.065 m. The outliers are flat-roof edge returns at
  u 5.79–5.90 and wall-face returns. The step stays at u 5.70.
- **3 (low), fixed or checked.**
  - The door leaves are now a skin with two real holes. The glass sits 20 mm behind the leaf face (w 0.01, v 12.26),
    with dark reveals.
  - The pilaster tops under the surround head were dropped. The porch entablature top now meets the slab underside
    (it was 2 cm into the slab, coplanar with its W end).
  - The window-hood and lintel hits at Z 8.22 / 8.12 and the surround soffit at Z 8.20 were false positives: those faces
    share an edge, but `audit.py` compared bounding boxes in a frame rotated 5.31° from the walls.
  - `src/coplanar_check.py` (new, read-only) clips same-facing coplanar faces exactly
    (`renders/review/coplanar_after_fix.txt`). Six pairs are left, all hidden:
    - `M_Main` E face under the chimney E faces, 6 cm behind the E brick skin;
    - `M_Main` / `M_Cornice` W ends, inside `M_WestFill`;
    - three pairs of at most 0.011 m², inside the massing or the porch beam.
- **4 (low), not changed.** The review estimates the fire-escape top landing at h 7.9 ± 0.4. Raising it would put the
  deck across the attic window (h 7.55–8.70), and the review's own reading moves the second-floor sash off the lower
  landing. The lidar can't settle either, so the landing stays as modelled and the manifest note records the doubt.
- **5 (low).** No change needed (chimney caps within lidar spread).
- **6 (low), partly fixed.**
  - Added: two white pipe stubs at grade on the E wall (v 2.55 / 2.80).
  - The "second ground window" is most likely the existing ground sash on the deck block's E face (u 5.30, v 1.0).
  - Not modelled: the base course (it would need a 9th material or would clash with the boarded opening) and the stoop.
- **7 (low), fixed.** Capped front-E parapet stub: `MAT_BrickRed`, u 6.60…6.95, v 11.65…12.25, cap to h 8.20. Its E
  face is 4 cm proud of the skin and the coping, so no faces coincide.
- **8.** Recorded in the manifest `note`.

After the fixes:
- `hero.mjs verify`:
  - roof median |res| 0.105 m, p95 0.173 m (unchanged);
  - tolerant IoU 0.4804 (was 0.4069);
  - lidar-only cells 212 (was 242), model-only cells 0.
  - The waiver was re-counted with `src/iou_cells.py`, which now includes the fill boxes: 44 W neighbour, 161 trees,
    11 shrubs / 4628 porch, 1 DSM-only (217 under its masks). Masked tolerant IoU 1.000.
- `hero.mjs stats` ok: 3,412 triangles, 8 materials, SHADOW 168 / 3,000, COLLIDER 2,069 / 16,000, no collapse.
- Pack: `public/models/henry_4626.glb`, 117.6 kB, 8 meshes / 8 primitives, 3,402 tris, `--glass-id` (40 punched glazing
  tris), `"ok": true`.
