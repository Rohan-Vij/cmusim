# Morewood Gardens: independent fidelity review

Reviewer pass 3, 2026-12-02. I did not build this model and changed nothing in it: `blender/morewood_gardens.blend`
(saved 01:20 by `src/facades.py`) was opened read-only in background Blender and never saved. Every probe and
render ran from scratch scripts outside the repo, and verify/stats wrote their JSON to scratch, so `hero/*.json`
is unchanged. Frame: X = east, Y = north, Z = NAVD88 − 272 m. Building grid G as in NOTES.md (TH = −24.3°,
`x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`).

## State of the model

The massing and facade passes are both complete in the .blend. The facade pass was not left half done:
`MOREWOOD_GARDENS` holds `_MASSING` (27 volumes), `_FACADE_S/_N/_W/_E`, `_WINDOW_DETAIL` and `_ROOFS`, 130 meshes in
all. No other Blender process had the file open while I worked.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.05 m, p95 0.38 m, bias −0.05, 0 model-only cells. Model max 41.97 equals the DSM max (west stack). |
| Massing | 4 | The slab, stepped faces, both mansard wings, cross gables, penthouses, podium blocks, porch and pavilion all match the lidar. Two places are off: the **pavilion roof is ~1 m low on its west half**, and there are rooftop items at 16.0 on the SW podium that the model lacks (defects 1 and 2). |
| East / courtyard and Morewood Ave ends | 4 | In the eye-level render from the Morewood Ave pano spot, the U-shaped courtyard, rubble-stone base, limestone water table and string courses, paired and single sashes, front gables over limestone-framed stacks, half-timbered top storey and courtyard door all read correctly. The courtyard door could not be confirmed (a tree hides it). |
| West (parking lot, service yard, entrance) | 4 | Brick down to grade, courses at 16.1 / 25.6 / top storey, the tall stack, two service doors, glazed lounge pavilion with sunshade, porch door under the white steel canopy, and the cream louvre block. The entrance attribution is still open (defect 3). |
| South (podium, slab above link, SE wing) | 4 | No windows are buried behind the podium blocks. Podium windows have sills and limestone surrounds. The slab's south face above the link is detailed. |
| North (N wing, slab N end) | 4 | Two-storey rubble base where grade drops, with limestone surrounds, dormers and cross gable. |
| Roofs | 4 | Crenellated parapet with limestone coping (merlons 36.43–36.90), slate mansards with flat wells, dormers, penthouses and chimneys with caps, and membrane flat roofs. The pavilion roof profile is wrong (defect 1). |
| Ground contact | 4 | Volumes start ~1 m below the DEM, so nothing floats. Porch door sill 10.63 against DEM 10.67–10.69 (OK). Courtyard door sill 13.15 against DEM 12.79–13.02 (one step, plausible). The two service doors are 6–15 cm buried (defect 5). |
| Model quality (web) | 4 | 33,115 visual tris (budget 60k). 9 shared-vocabulary materials. `MAT_Glass` is the only glass and naming is clean. `SIGN_1` is 10 tris with `text`, faces −u (outward, checked by ray cast) and stands 3 cm proud of the porch skin. Shadow proxy 592 tris, collider 1,372 tris. Every massing volume is closed with positive volume. Minor issues: band-end slivers at corners and some hidden faces (defects 6–7). |

## Lidar metrics

`hero.py verify` re-run (scratch JSON). The figures are identical to `hero/verify.json`:

| Metric | Value | Target / gate |
|---|---|---|
| roof_residual_median_abs | 0.05 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.38 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | **0.8993** | ≥ 0.97 ✘, gate 0.95 ✘: **needs the waiver** |
| iou_lidar / iou_osm | 0.8108 / 0.8743 | |
| cells lidar-only / model-only > 1 m | 352 / 0 | model-only 0 ✔ |
| model_max_z / dsm_max | 41.97 / 41.97 | |

**IoU waiver: I endorse it.** I re-ran `src/classify_cells.py` (read-only). Of the 352 lidar-only cells, 85 are
Morewood E-Tower, 177 are trees and 90 are "solid". The neighbour+tree-masked tolerant IoU is **0.972**, which
meets the 0.97 target. The 90 solid cells are:

- ~75 single-return courtyard crowns at u 159–172, v 136–169. They stand 4–7 m above grade and the DSM top jumps
  16–20 m from one cell to the next, so these are the two big courtyard trees close to the slab's east face.
- 11 cells of the trash compactor at u 138.8–140.2, v 148.9–155.2, top 13.2. This is a landscape prop.
- One cell at (128.4, 133.7), h 3.2, west of the pavilion: a small grade object.

None of these is a missing part of the building.

Worst roof cells:

- Mansard ridge and cross-gable edges, e.g. world (235, 96), (239, 86), (218, 37), (225, 91): DSM ~35.2 against a
  model well/slope at 32.5–34.3. These are 1-cell smears at the ridge/well break, and the shape is right.
- The SW podium, world (174, 39–43) and (178, 46): see defect 2.

`hero.py stats`: ok (numbers as in the scorecard).

## Defects (priority order)

No high-severity defects. The model is ready for export once the mediums below are fixed or consciously deferred.

### Medium

1. **Pavilion roof too low on its west half** (`M_EntrancePavilion`, G u 134.4–140.6, v 124.2–135.2, world centre
   ≈ (178.7, 61.6)).
   - Lidar p50 by 1 m u-strip over v 125–134: 134.5 → 14.11, **135.5 → 16.07**, **136.5 → 16.59**, 137.5 → 17.05
     (ridge), 138.5 → 16.86, 139.5 → 16.32, 140.5 → 15.79.
   - The model is a straight 14.0 → 17.1 pitch over u 134.4 → 137.5 (15.1 at u 135.5, 16.1 at u 136.5), so it is
     ~1.0 m low and 0.5 m low there. The east slope (16.1 eave) fits.
   - The lidar reads as a ~16.0 west eave at about u 135.3, with only the outer ~0.9 m (the sunshade/fascia) at
     14.0.
   - Fix in `src/massing.py` `PAVILION`:
     - Set eaveW to ~15.9 at u ≈ 135.3. Keep the ridge at 17.1 / u 137.5 and the east eave at 16.1.
     - Model the 14.0 sunshade as a separate low element over u 134.4–135.3 in `facades.py`.
   - Then let `FAC_PAV_W/S/N` glazing run up to ~15.5. This also matches the "two tiers tall" lounge in NOTES open
     point 1.
2. **Rooftop items on the SW podium are missing.**
   - Over `M_Podium_West` at G u 141–144, v 106–110 (world ≈ (174–176, 38–43)), the lidar p90 is 15.7–16.0 while
     the p50 stays at the 14.87 roof. So an object ~1.1 m tall covers part of each cell.
   - The worst cells (174, 39–43) at 16.0 are the same feature, and so is (178, 46) at 16.49 (u 143.3, v 115.2),
     which reaches about 0.3 m past `M_Podium_NW`'s east face at u 143.0.
   - Fix: add a ~3 × 4 m box, top ~16.0, at u 141–144, v 106–110 (louvred `MAT_WhiteSteel` like the NW enclosure,
     or plain plant units). Optionally extend `M_Podium_NW` to u ≈ 143.5. This is NOTES open point 2.
   - Check the 2026 3D imagery first. NOTES reads it as the louvre enclosure running south, but the p50/p90 split
     points to discrete units rather than a continuous wall.
3. **The residence's entrance is unverified.**
   - The only modelled public door is the porch door (`FAC_M_Porch_03_detail`, G u 137.2, v 121.3–123.1, world
     ≈ (175.2, 54.9)), and `SIGN_1` beside it is a Cyert Center plaque.
   - CMU confirms the Cyert Center for Early Education occupies the first floor of Morewood Gardens, so the porch
     may be the childcare entrance rather than the dorm's front door. Google's "Morewood Gardens Front Door" pin
     sits on the pavilion, which NOTES says has no door.
   - Fix: in Street View at the front entrance, confirm whether the dorm uses the porch door or a door on the
     pavilion's N face or the link (G u 140.6–142.2, v 124.2–135.2). Model it if it is separate. Also check the
     wing ends on Morewood Ave for doors; none are modelled.
4. **Export must carry the IoU waiver.** A plain `hero.mjs verify morewood_gardens` fails the gate (I reproduced
   `ok: false`, "iou_lidar_tolerant 0.8993 (>= 0.95)") and would overwrite `hero/verify.json` without
   `iou_waiver`.
   - Fix: always run `node scripts/hero.mjs verify morewood_gardens --accept-iou "<the iou_waiver text now in
     hero/verify.json>"` before manifest, so `metrics.iouWaiver` lands in the manifest.

### Low

5. **Service doors slightly buried.**
   - `FAC_MAIN_13_detail` doors at G (143.16, 148.0) and (143.16, 145.5), world ≈ (191.4, 76.0) / (190.4, 73.7),
     have sills at 10.64 against DEM 10.78 / 10.70.
   - Fix: set both sills to the local DEM (10.78 / 10.71) in `facades.py`, or accept it, since the sim's terrain
     sits on the DEM.
6. **Band-end slivers at corners** (coplanar, different materials, 0.02–0.08 m² each, so they may z-fight up close).
   - Pairs: `FAC_MAIN_03`×`FAC_MAIN_02` (u 160.22, v 134.60, z 35.0), `FAC_MAIN_05`×`FAC_MAIN_04` (157.82, 146.40,
     35.0), `FAC_MAIN_06`×`FAC_MAIN_07` and `FAC_MAIN_08`×`FAC_MAIN_09` (z 26.27), `FAC_MAIN_00`×`FAC_MAIN_01`
     (162.98, 124.11, 35.7), and `FAC_SE_00`×`FAC_SE_01`, `FAC_N_00`×`FAC_N_01`, `FAC_N_02`×`FAC_N_03` (z 16.70,
     water table).
   - In each pair, limestone band ends overlap the neighbouring wall's brick.
   - Fix: stop bands 1–2 cm short of the corner, or mitre them.
7. **Hidden geometry.**
   - `FAC_MAIN_01` (u 162.8–163.1, v 124–134.8) and most of `FAC_MAIN_09` (u 162.3–162.6, v 170–179.4) lie inside
     the wing volumes below z 35.0. That is ~280 tris that are never seen.
   - There are coincident internal massing faces (same material) between the podium blocks and the slab, e.g.
     `M_Podium_West`/`M_Podium_South` at u 152.3, and `M_MainTower`/`M_Podium_Link` at v 124.2.
   - These are harmless and cost little. Clip the skins to the exposed z range (above 35.0 there) if tris are needed.
8. **`SIGN_1` wording is unverified.**
   - The object currently reads "Carnegie Mellon / ^^The Margaret Cyert Center / ^^for Early Education / ^^and
     Program for Collaborative Learning", with one illegible word between "Margaret" and "Cyert" left out.
   - CMU's published name is "Cyert Center for Early Education". Leaving out a word may produce a name that is not
     on the plaque, and the last line is unconfirmed.
   - Fix: re-read the plaque. If it is still illegible, keep only the lines read with confidence.
9. **Half-timber infill colour** (wing-end top storey, `FAC_SE_01_detail` / `FAC_N_03_detail` at z 29.0–31.95) is
   cream limestone. NOTES says it could be red-brown. Check it in a closer pano.
10. **N wing east edge** (u 186.4, a compromise between the ridge returns at 185.8 and the SE wing's 187.2) is
    unresolved. Leave it unless imagery can resolve it.
11. **Trash compactor** (G u 138.3–140.8, v 148.8–155.4, top 13.15, world ≈ (190, 80)) is correctly left out of the
    hero. It should go into the landscape spec for the service yard, with the blue dumpsters.
12. **Collider note** (not a defect): at the 48 m step, all 65 facade/roof skins are replaced by yaw-aligned boxes
    (1,372 tris). Each box stays a thin slab on its wall plane, or reaches into the massing where gables add depth
    (e.g. `FAC_SE_00` v 119.0–121.3). So no box blocks the courtyard or a walkway. Recessed doors become flush,
    which is fine because the massing behind them is solid.

## What I could not check

- **Google 3D obliques and Street View.** I tried Chrome under the render lock. The 3D tiles stayed grey, as in the
  massing pass, and only a top-down satellite frame rendered once. That frame confirms the plan arrangement: E-Tower
  on Forbes, podium north of it, "Morewood Gardens Front Door" pin on the west lounge, the "Early Education" label on
  the west side, and the U courtyard opening to Morewood Ave. Bay counts, window modules and materials were therefore
  judged only against NOTES' own imagery survey and my renders, not against my own imagery.
- My renders (scratch only, not kept): WORKBENCH top-down and 8 obliques at 45° steps (140 m out, 95 m up), plus
  EEVEE eye-level views at NOTES' pano spots (`sv_morewood`, `sv_lot`, `sv_yard`, `sv_door`, `sv_north`). They show
  no gaps, flipped normals or floating parts.

## Fixes after review (export pass, 2026-12-02)

All fixes are scripted in `src/massing.py` and `src/facades.py`; both were re-run in that order (headless Blender)
before verify, export and pack.

| # | Defect | What changed |
|---|---|---|
| 1 | Pavilion roof ~1 m low on its west half | `massing.py`: `M_EntrancePavilion` is now a stepped section. A low tier over u 134.4–135.3 keeps the 14.0 flat roof (the sunshade / outer 0.9 m), the lounge's west wall rises at u 135.3 (`PAV_STEP_U`) to a 15.9 eave (`PAV_STEP_Z`), then the 17.1 ridge at u 137.5 and the 16.1 east eave as before. Model at the lidar strips: 135.5 → 16.0 (lidar 16.07), 136.5 → 16.6 (16.59). `facades.py`: new `PAV_W2` clerestory wall (glass 14.1–15.5, cream mullions, sill rail and fascia) on the step, and a clerestory band 14.05–15.5 on the pavilion's S and N faces east of u 135.45. |
| 2 | Rooftop items on the SW podium missing | `massing.py`: new `M_Podium_RoofUnit` (u 141.0–143.4, v 106.5–111.5, 14.81 → 16.0, `MAT_WhiteSteel`) standing on `M_Podium_West`; `M_Podium_NW` extended from u 143.0 to 143.5. `facades.py`: both get the cream vertical-louvre treatment (`LOUVRE`). A first try to u 144.0 overshot one cell ((177, 42): model 16.03 vs DSM 14.89), so the unit stops at 143.4. The former worst cells (174, 39–43) and (178, 46) are gone from the worst list. |
| 3 | Residence entrance unverified | **Deferred.** Chrome / Street View could not be opened: the machine-wide render lock was held exclusively by a GPU benchmark for the whole pass (a 10-min wait timed out). The porch door stays the only modelled public door. Check the pavilion N face / link and the wing ends in Street View on the next pass. |
| 4 | Plain verify drops the waiver | verify was run with `--accept-iou` (waiver text updated with this review's classify_cells numbers: ~85 E-Tower, ~177 tree + ~75 courtyard-crown cells, ~11 compactor cells, masked IoU 0.972); `metrics.iouWaiver` is in the manifest. |
| 5 | Service-door sills 6–15 cm buried | `facades.py`: each service door's sill is the DEM at the door (`w.g_at(cen, 0.6)`), not the run's minimum grade. |
| 6 | Band-end slivers at corners | `facades.py`: water tables, string courses and the stone-storey course stop `BAND_IN` = 1.5 cm short of the skin corners. |
| 7 | Hidden geometry | Not changed (harmless, ~280 tris). |
| 8 | SIGN_1 wording | Now only the lines read with confidence plus CMU's published name: "Carnegie Mellon / ^^Cyert Center / ^^for Early Education". |
| 9, 10 | Half-timber infill colour, N wing east edge | Not changed (need closer imagery). |
| 11 | Trash compactor + dumpsters | Out of scope for the hero: belongs in the service-yard landscape spec (G u 138.3–140.8, v 148.8–155.4, top 13.15, world ≈ (190, 80)). |
| — | UVs | `massing.py` now writes box-projected UVs (1 unit = 1 m) on every massing volume; facade meshes already had them. |

After the fixes (`hero/verify.json`, run with the waiver): roof median |r| 0.05 m, p95 0.37 m (was 0.38), bias −0.04,
iou_lidar_tolerant 0.8993 (waived; masked 0.972), 0 model-only cells, model max 41.97 = DSM max. `hero.mjs stats`: ok,
33,651 visual tris, 9 materials, SHADOW 612, COLLIDER 1,440 (no collapse). Pack: `public/models/morewood_gardens.glb`
712.9 kB, 8 meshes / 9 primitives (incl. SIGN_1), 33,641 tris, ok. Manifest `data/heroes/morewood_gardens.json` with
3 viewpoints and the published sources; `hideProcedural` is empty (no other OSM way lies under the model).
