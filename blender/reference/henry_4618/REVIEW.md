# 4618 Henry St.: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model. I only reviewed it and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification, and a raw-point
  fit per roof region. Adapted from the Boss House review; output in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders, with REF hidden except the terrain and `REF_neighbors`. Pass `nonb` to hide the neighbours.
- `reveal_probe.py`: the horizontal faces inside the window reveals.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `henry_4618`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: origin (−212.818, 131.278),
rotated +5.28°; +u = ENE (toward 4620), +v = NNW (toward Henry St). h = Z − 6.40. Front heights "+x" are above the
forecourt, ZF = 6.26. Model: `HENRY_4618` in `blender/henry_4618.blend`, built by `src/massing.py` and `src/facades.py`.
It has 27 mesh objects, 1,302 tris, 8 materials and 1 sign (`SIGN_1`, text "4618").

Evidence used:
- `hero.mjs verify henry_4618 --accept-iou "<NOTES reason>"` and `hero.mjs stats henry_4618`, re-run. Both are identical
  to the facade pass.
- `audit.py`:
  - 9 massing volumes, 0 non-manifold edges, all with positive volume;
  - BURIED (glass whose bottom is more than 0.15 m below the DEM 0.6 m outside it) is empty;
  - a coplanar scan;
  - a re-run of verify's masks that sorts every lidar-only cell;
  - raw class-1 points ray-cast onto the model, per roof region.
- WORKBENCH renders in `renders/review/`:
  - `top`;
  - 8 obliques `obl000`…`obl315`: 30 m out and 36 m up, numbered by the world heading the camera looks toward;
  - eye level at the three Street View pano spots of NOTES.md: `front`, `nw`, `w_lot`;
  - close views: `front_close`, `door`, `w_close`, `w_rear`, `slot_front`, `slot_top`, `sill_w`;
  - `ne` falls inside the REF block of 4620 and shows nothing useful.
- Google Maps, Dec 2026. Viewed only; nothing was saved or traced.
  - Top-down, north up.
  - A 3D oblique from the W over the INI lot, looking E.
  - Street View, Nov 2024:
    - pano `IyXG-nqScURsIjF_Roa8nQ` (front, head-on), headings 178 and 190 at fov 45;
    - pano `DD552HJDPsp_PJXPAfWgIQ` (NW corner), heading 150;
    - pano `6lWVxcHP5GtqhsvP7mD-YQ` (W gable from Henry St / the INI lot), heading 100.
  - The 3D obliques from the N are blocked by Fairfax Apartments across Henry St.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Raw points against the model** (`audit.py` RAWFIT, median / median abs): front slope +0.001 / 0.028 m (388 pts), back-slope W strip +0.004 / 0.016, rear addition −0.024 / 0.031, ell W −0.006… +0.006 / 0.023, ell E −0.012 / 0.023, ell flat −0.010 / 0.040, lean-to −0.009 / 0.066, dormer −0.011 / 0.021. **Chimney:** the top points are at h 9.35–9.58 against the model's 9.60; the region median −0.24 comes from the roof points around the stack. **Front wall:** the massing is at v 16.00 against returns at p50 15.88 / p90 15.95, so the skin face (16.12) is about 0.2 m proud (defect 5). **Verify:** roof median 0.034, p95 0.278, 0 model-only cells. |
| Massing | 4 | Lidar and Google agree on a 2½-storey gable block with a front shed dormer (centre u ≈ 3.6 in the top-down, same as the model) and a light W-end chimney on the front slope. Behind it are the flat-roofed third-floor rear addition, a lower ell, and a one-storey lean-to by the INI tower. Google 3D from the W shows the same order. Unconfirmed: the open 0.75 m slot between the lean-to and the main back wall (v 4.75–5.50), and the ell's roof form. Rooftop units are missing (defect 4). |
| Front (Henry St) | 3 | Matches Street View: three bays, the E-bay entrance with a flat hood, recessed glazed door and transom, the red-brick stoop with a black rail on its W side, "4618" just W of the door, 1-over-1 ground windows with brown lintels, the concrete plinth, the boxed brown cornice, the bench posts and the wood enclosure at the W corner. **The second-floor windows are clearly too short** against the ground-floor ones (defect 1): from the same pano spot, the render gives an upper/ground height ratio of 0.51 and the photo 0.78–0.85. |
| W gable & rear | 4 | Matches the NW and W panos: blank grey-painted gable, the tall attic window under the apex, meter boxes with conduit, a wall lamp, corner downspouts, the light-wood bin enclosure, the dormer and chimney above, then the shed-roofed rear part with one window and the lower lean-to with two windows. The second ell window, the rear S face and the slot at v 4.75–5.5 are not visible anywhere; they are assumptions (defect 7). |
| Roofs | 4 | Grey shingle main and ell slopes, membrane flat roofs, brown rakes and cornice, gutters, chimney cap. Google top-down and 3D show HVAC boxes on the rear addition, a vent on the back slope / ridge, and a small item on the front slope near the E end. None is modelled (defect 4). |
| Ground contact | 5 | BURIED is empty. Skins are buried 0.5–1.2 m. Stoop and enclosure bottoms are at −0.16…+0.01 m against the DEM. The door sill +1.20 sits on the 6-riser stoop top (+1.18). |
| Model quality (web) | 4 | 1,302 / 60k tris. Glass naming ok (`MAT_GlassDark`, double-sided). SHADOW 132 / 3,000, COLLIDER 851 / 16,000. Massing closed; detail objects and `SIGN_1` have `cm_collide = 0`; `SIGN_1` is a 10-tri panel with `text`. Problems: sill tops coplanar with the reveal sills (defect 3), a 0.59 m seam against the procedural 4620 block (defect 2), and the 8 materials already at the pack cap. |

## Lidar metrics

`hero.mjs verify henry_4618 --accept-iou "<reason in NOTES / verify.json>"`, re-run 2026-12-11 and unchanged:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.034 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.278 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.03 m | |
| iou_lidar (raw) | 0.3098 | |
| iou_lidar_tolerant | **0.4293** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.8421 | |
| cells lidar-only > 1 m | 234 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 16.22 / 16.65 | |

My own classification of the 234 lidar-only cells (`audit.py`, `lidar_only.json`). All are in the 6 m ring and none is
inside the OSM outline.

| class | cells | what it is |
|---|---|---|
| neighbour way/543159694 | 102 | the 4620 Henry St block E of the party wall |
| neighbour INI (way/44156184) | 41 | the INI building S of the gap |
| multi-return, spread > 1.5 m | 55 | the street-tree crown over the forecourt and sidewalk |
| solid > 4 m | 29 | 13 at u −4.5…−2.2, v −3…+0.1, flat h 7.3–7.8: the INI round stair tower W of the lean-to, outside INI's OSM outline (Google top-down and the NW pano show the tower there). 10 at v 18.3–22.8, h 4.7–10.9: the same street-tree crown. 6 at u 8.8–10.8, v −1.3…−0.2, h 11.3–11.9: the back of the 4620 block / INI, S of 4620's OSM outline. |
| DSM only / low / high | 5 / 1 / 1 | interpolation and crown edges |

None of these cells is 4618 structure. **The waiver in verify.json is fair** and agrees with the builder's own count
(105 / 42 / 85 / 2 with a slightly different split).

**`hideProcedural` stays empty.** way/543159694 is a separate building:
- Street View shows the "4620 Henry St" sign at its corner.
- Its front stands about 5 m forward of 4618.
- Google lists Wise Telemetry, Project Olympus and Speak Y'all on it.

way/543159704 is out of scope.

## Prioritized defects

There are no HIGH defects. The lidar fit is excellent, nothing floats or is buried, and the budgets pass.

### MEDIUM

**1. The second-floor front windows are about 0.3 m too short, and the ground-floor windows about 0.2 m too tall.**
- **Where:**
  - `F_Front_skin` openings and `F_Front_detail` frames / sashes / sills / lintels (`HENRY_4618_FACADE_N`,
    `HENRY_4618_TRIM_DETAIL`).
  - Second floor: centres u 5.70 / 3.37 / 1.25 (u 5.22–6.18, 2.90–3.85, 0.77–1.73), Z 11.155 → 12.575 (+4.90 → +6.32).
  - Ground floor: u 2.84–3.91 and 0.71–1.79, Z 7.875 → 10.325 (+1.62 → +4.07).
- **Evidence:**
  - Pano `IyXG` heading 190, pitch 14, fov 45, measured on the E upper window over the door and the W upper window:
    - upper / ground opening height ratio 0.80 (E) and 0.85 (W);
    - the floor band between them is 0.45 × the ground window;
    - the upper heads sit about 0.3 m under the cornice.
  - The NW pano `DD55` gives 0.86.
  - The model, rendered from the same spot (`renders/review/front.png`, pitch 14), gives 0.51; its actual ratio is
    1.42 / 2.45 = 0.58.
  - Scaled on the door leaf (about 2.1 m) and the lidar soffit (+6.72), the real openings are about:
    - ground floor +1.62 → +3.9 (2.25–2.3 m);
    - second floor +4.75 → +6.40 (1.65–1.75 m).
  - The sills, the 0.8 m floor band and the bay centres are right.
- **Fix:** in `facades.py`, set the ground-floor window head to about +3.92 (Z 10.18) and the second-floor openings to
  +4.72 → +6.40 (Z 10.98 → 12.66). Move the lintels and the meeting rails with them, and keep the sill heights.
  - Check that the upper heads stay under the frieze band and soffit (Z 12.84 / 12.98).
  - Re-render `front` and `front_close` (`multi.py … front front_close`, inside the lock). The upper/ground ratio in
    `front.png` should come out at about 0.75.

**2. A 0.59 m seam between the hero and the procedural 4620 block (way/543159694).**
- **Where:**
  - The hero's E walls stop at the lidar party wall, u 6.88: `M_Main_Walls`, `M_Rear_Addition`, `M_Ell_Walls` and the
    roof slabs.
  - way/543159694's OSM W wall, which stays procedural, is at u 7.47 over v 0.60…21.85; its outline is about 0.6 m E,
    like 4618's own OSM way.
  - So a full-height slot, u 6.88…7.47 by v 0.60…16.58, opens between the two buildings: about world (−207.5, 137.4) to
    (−206.6, 148.4). It is open to the sky above 4618's roof line.
- **Evidence:** `ref.json` neighbours, re-projected to grid G in this review. `slot_front.png` and `slot_top.png`:
  - from the forecourt and from the air, the 4620 W face rises right behind 4618's E eave line;
  - in the sim, the 0.59 m gap between them shows as a dark crack at the front E corner and along the whole E eave.
- **Fix:** `data/overrides.json` cannot move an outline, and lanes must not edit it anyway. So close the gap in the model:
  - In `massing.py`, add `M_PartyWall_Fill` (`MAT_PaintedMasonry`, in `HENRY_4618_MASSING`): the 4618 E elevation
    outline at u 6.88 (grade Z 5.62; front eave h 6.84 at v 16.58 → ridge 9.52 at v 10.90 → addition 9.10 at v 5.50 →
    ell E 7.30 at v 5.55…−0.42), extruded from u 6.88 to u 7.50, over v 0.60…16.58.
  - Alternatively, extend the E edge of every massing and roof object to u 7.50 over the same span.
  - Run the front cornice / fascia to u 7.50 too, so the corner reads as a party wall.
  - Lidar effect: a strip 0.6 m wide stays inside the 1 m tolerance, so `cells_model_only_beyond_1m` stays 0. Re-run
    verify to confirm.
  - If the integrate step ever fixes 4620's outline (u 6.95), the filler is simply hidden inside it.

### LOW

**3. Sill tops are coplanar with the reveal sills (z-fighting on every window sill).**
- **Where** (`reveal_probe.py`): the `MAT_Concrete` sill top and the wall material's reveal-bottom face share Z and
  overlap 0.11 m deep across the full opening width:
  - `F_Front_skin` at Z 7.875 (2 ground windows) and Z 11.155 (3 upper windows);
  - `F_West_skin` at Z 13.65 (attic window);
  - `F_Add_W_skin` at Z 14.1;
  - `F_Ell_W_skin` at Z 10.7 (2);
  - `F_Lean_W_skin` at Z 7.747 (2).
- **Impact:** WORKBENCH resolves the tie, but WebGL will flicker at distance, mostly on the W and lean-to sills, which
  are seen from above eye level.
- **Fix:** in `facades.py`, do not emit the reveal-bottom face where a sill is added; the sill already runs to the
  glass. Or drop the reveal bottom 3 mm. The lintel / reveal-soffit hits in `audit.txt` (Z 10.255, 10.325, 12.575) are
  false positives of the bounding-box test: those faces abut at v 16.12 and do not overlap.

**4. No rooftop equipment.**
- **Where:**
  - About 4 light HVAC / vent boxes on the rear-addition membrane (`M_Rear_Addition` top, u 1–6, v 6–10.5);
  - a small vent at the ridge / back slope;
  - a small box or skylight on the front slope near the E end (u ≈ 6, v ≈ 14), seen in the top-down;
  - a plumbing vent stack near the apex of the W gable (W pano).
- **Fix:** optional. Add 3–4 boxes 0.6–1.0 m in `MAT_Concrete` / `MAT_PaintedMasonry` with `cm_collide = 0`. Use no new
  material.

**5. The front skin is about 0.2 m proud of the lidar wall.**
- **Where:** the `F_Front_skin` face is at v 16.12. The wall returns are at p10/50/90 15.72 / 15.88 / 15.95, and the
  massing is at 16.00.
- **Fix:** none required. It is inside the scatter, and the cornice overhang still reads (0.46 m).

**6. `SIGN_1` sits about 0.2–0.3 m low.**
- **Where:** `SIGN_1`, u 4.38–4.72, Z 9.23–9.35 (+2.97 → +3.09). The head-on pano puts the numerals level with the top
  of the door leaf / transom bottom: about +3.25, 37 % down from the ground-window head.
- **Fix:** optional, raise it to Z ≈ 9.45–9.57.
- **Integrate step:** the integrate step should still add the `data/signs.json` style from NOTES.md (dark sans
  numerals, no background). Without it, the hero default draws light numerals on tan.

**7. Assumed or unverified parts (note them in the manifest; no change):**
- the open slot v 4.75–5.50 between the lean-to N face and the main back wall (no lidar returns; not visible in any view);
- the second ell W window (v 1.3);
- the rear S faces;
- the bench: the photos show two dark posts against the plinth, but a plank is not clearly visible;
- the door surround and hood are blue-grey in reality and modelled in `MAT_TrimDark`, because of the material cap.

**8. Site items (not this hero):** the street tree over the forecourt (its trunk is in front of 4620), the brick-paved
forecourt, and the INI tower. At integration, run `tree_hero_clash.py --hero henry_4618`. The lidar crown cells at
v 18–23 are a real tree, so expect a crown edit, not a removal.

## Notes for the export lane

- **Verify gate:** keep `--accept-iou` with the verify.json reason. The counts above confirm it.
- **Fix order:**
  - Defect 2 in `massing.py` (needed).
  - Defects 1 and 3 in `facades.py`. Defect 1 is needed for a faithful front; defect 3 is cheap.
  - Then optionally 4 and 6.
- **Re-run after the fixes:**
  - `facades.py` (it re-execs the massing);
  - `verify --accept-iou …`, `stats`, `export` and `pack`;
  - `renders/review/audit.py`: BURIED must stay empty and the massing closed;
  - `renders/review/reveal_probe.py`: no sill pairs printed;
  - `multi.py … front front_close slot_front slot_top`, inside the render lock. Pass an absolute output directory: a
    relative one lands under `C:/blender/reference/…`.
- **Budgets:** plenty of room (1.3k / 60k tris). Do not add a 9th material.
- **Manifest:**
  - `hideProcedural` stays [];
  - `sources`: USGS 3DEP and Street View Nov 2024, as in NOTES.md;
  - viewpoints: the head-on pano spot (−207.2, 159.3) looking S, and the NW spot (−219.5, 158.3).

## Fixes after review (export pass)

All fixes are in the scripts. Run `src/facades.py` (it re-runs `src/massing.py`). Backups of the pre-export scripts are
`src/*_preexport.py.bak`.

1. **Front windows (medium), fixed.** Ground-floor windows are now +1.62..+3.88 above the forecourt (were ..+4.07). The
   second-floor windows are now +4.56..+6.38 (were +4.90..+6.32), and their lintels stay under the frieze (+6.50). The
   true height ratio is 0.79. In `renders/export/front.png` from the IyXG pano spot it reads about 0.7, because the
   camera looks up at the upper row. Lintels, meeting rails and sills move with the openings.
2. **Slot to 4620 (medium), fixed.** `massing.py` adds `M_PartyWall_Fill`, a closed prism from u 6.88 to u 7.50 over
   v 0.60..16.58 that carries the 4618 east elevation. Its outline is: grade, front wall, cornice step at h 6.58, front
   slope to the eave, addition shed, ell flat patch at 8.17, and the ell party-wall eave at 7.30. The front face is tan
   brick, the top is shingle or membrane, and the rest is painted. These parts now also run to the 4620 wall: the front
   skin, plinth, frieze, cornice (soffit, fascia, crown, bed moulding), the addition's S coping, and the stoop (u 7.47).
   `renders/export/slot_top.png` and `slot_front.png` show no open gap. Verify still has 0 model-only cells.
3. **Sill z-fight (low), fixed.** A window with a sill no longer gets a bottom reveal face, because the sill top covers
   the reveal depth. `reveal_probe.py` now prints only the lintel/soffit false positives and no sill pairs.
4. **Rooftop equipment (low), added.** There are 4 boxes on the addition flat roof: 3 Concrete HVAC boxes of 0.6-0.75 m
   and 1 Painted vent. There is also a low painted box on the front slope near the E end, and a dark vent stack near the
   W apex. All are in `F_Roof_detail` (cm_collide 0), with no new material.
5. **SIGN_1 (low), raised** to Z 9.45..9.57. The `data/signs.json` style is still left to the integrate step.
6. Defects 5, 7 and 8: no model change. They are recorded in the manifest `note`.

**After the fixes:**
- Verify (with `--accept-iou`, reason updated to 222 cells): roof median 0.055 m, p95 0.398 m, tolerant IoU 0.459,
  0 model-only cells. The gate passes; the only target missed is IoU, which is covered by the waiver.
- Stats: 1,380 tris, 8 materials, shadow 172 tris, collider 937 tris, all ok.
- Pack: 62.9 kB, 8 meshes / 8 primitives, 1,370 tris, ok.
- `audit.py`: the massing is closed. The new coplanar pairs are all hidden interior faces at u 6.88 (the old east faces
  against the fill) or bottom faces at grade.
