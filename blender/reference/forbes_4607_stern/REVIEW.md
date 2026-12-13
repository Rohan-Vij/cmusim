# Joseph Stern Building (Hillel JUC), 4607 Forbes Ave (`forbes_4607_stern`, OSM way/172661098): independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts that do not call `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`. It covers:
  - per-object bounds in grid G, materials, `cm_collide`, `text`, massing closure and volume, zero-area faces;
  - coplanar same- and opposite-facing overlaps inside the model, and against the neighbour heroes (appended in memory);
  - `REF_terrain` along the front and behind, and the undersides of the model;
  - rays toward the main door through the render colliders and through `COLLIDER_FORBES_4607_STERN`, which is built in memory
    with `kit/proxies.build_all` (as `hero.py stats` does) and removed afterwards;
  - the front profile per height, the top-of-model profile, the glass and what is behind it, and the sign faces;
  - the neighbours: forbes_4609, craig_428_starbucks, craig_417 and craig_413, appended from their .blend files. It lists their
    vertices inside our extent and the tops across both party lines, the west slot and the east wall above Pepper Space.
- `multi.py` renders in WORKBENCH (back-face culling, cavity, shadows). REF is hidden except the terrain. forbes_4609,
  forbes_4611_chipotle, craig_428_starbucks, craig_417 and craig_413 are appended as context. `-- nofill` hides forbes_4609's
  `M_PartyWall_W_*`, and `-- noctx` drops the context. Views:
  - aerial: `top`, `obl000`–`obl315` (0 = from the north), `air_sw`, `air_se`, `roof`, `rear`, `court`, `slot_w_air`;
  - street: `st_front` (the Street View pano spot), `st_mid`, `st_door`, `st_recess` (under the band), `st_sw`, `st_se`,
    `st_up`, `st_eb`, `sign`, `slot_w` (the Starbucks junction), `party_e`;
  - variants: `*_nofill` (court, party_e, air_se, obl090) and `*_noctx` (st_sw, st_se, slot_w, top).
- `verify.log` / `stats.log`: `hero.mjs verify` (with the NOTES waiver) and `hero.mjs stats`, re-run. Both match NOTES.md
  (`verify_facadepass.json` is the facade pass's copy).

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `forbes_4607_stern`), released afterwards.

Frame: grid G from NOTES.md (the forbes_4611_chipotle grid): origin (-223.20, -49.50), TH 2.5°, +u east, +v north.
Stern spans u -22.64..-8.04 and v -0.75 (pylon) / 0.02..26.90. `FORBES_4607_STERN` has 54 mesh objects, 3,072 tris,
8 materials and signs `SIGN_1`..`SIGN_6`.

Evidence. Google imagery was viewed only; nothing was saved or traced:
- Street View Nov 2024, pano `QOiImORoF0or…` (south side of Forbes, G about (-13.9, -19.0)), heading 0, fov 90, pitch 12.
  I zoomed it on the curtain wall, the columns and pedestals, the band, the upper storey and the junction with the Starbucks block.
- Google Maps 3D: an oblique from the south (heading 0, tilt 55) zoomed on the Starbucks → Pepper Space row. I did not
  get a full set of 8 obliques. The building is a 14.6 m infill between taller blocks, so only the front and the roofs
  show. The lidar fixes the roofs to about 5 cm.
- Lidar: I re-checked the pylon lean myself from `src/_pts.npy` (see Massing).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs 0.048 m, bias -0.045, 0 model-only cells, 134 cells compared. The p95 of 1.199 m misses the 1.0 target. The worst cells are the rear-roof row just north of the 1 m step (world y -33 = G v ≈ 17.1). There the DSM's 1 m max takes in the front-roof edge (16.9–17.1 in `_pts.npy`, v 15.5–16.7) and `M_RTU_R1b` (top 17.50, from v 17.20), so the reading is smear, not a modelling error. Also in that list: one slot cell (-246, -47) that reads the Starbucks parapet. The IoU gate miss (0.5093) comes from the 6 m window around a narrow lot. NOTES and `lidar_only.py` put all of it on neighbours and Forbes Ave street furniture. **The waiver is justified.** The east party line (u -8.04, 1 cm into Pepper's measured wall) and the front planes (west upper wall v 0.02, band -0.10, east bay 0.6–1.0) are well argued. |
| Massing | 4 | Matches the Google 3D oblique: a three-storey front block, a pylon, the east bay with fin tops, a dark membrane roof with units, and a lower rear block. All 29 massing solids are closed with positive volume. The pylon lean (face v +0.22 at the base → -0.75 at the top) is surprising, but the lidar backs it. I re-binned the front returns per metre of height. The pylon's minimum v is +0.01 (Z 5), -0.16 (Z 9), -0.50 (Z 11), -0.64 (Z 15) and -0.71 (Z 19). Over the same heights the west pier stays at -0.04..+0.13, so the forward lean is real geometry, not noise. Held back by two inferred volumes: the 1 m light court (v 1.0–12.15, floor 7.50) and the west slot filler top (16.0). |
| South front (Forbes Ave) | 4 | Matches pano `QOiImORoF0or…` element by element: wide buff west pier; curved two-storey curtain wall on a brick base; two white columns on brick pedestals with two short hanging stubs between; the `A` placard on the right pedestal; the incised band `JEWISH UNIVERSITY CENTER` running from the pier to the pylon; the steel lantern on rods; the double door at the foot of the pylon; three upper bays, each with two windows split by a white tube, under a pale louvre band with a railing; and the east bay of glazing strips with white tube fins over white base panels, framed by a brick pier. Held back by: the curtain wall having one transom too few (defect 4), and a grey stucco strip plus an open notch at the Starbucks junction that the photo does not show (defect 2). |
| East / North / West | 4 | The east party wall above Pepper Space is buff brick (front block) and grey (rear block), with the 1 m light court. The rear wall over Union Grill's roof is plain grey with a coping, and has no door, which is reasoned. The west face is hidden by craig_417 / craig_428_starbucks. Ivy on the party wall is not modelled (acceptable). |
| Roofs | 4 | Front roof plane 17.0–17.35 and rear roof 15.8–16.1 follow the lidar fits. The model has the 1 m step with no parapet, the parapets with metal copings, base flashing, 13 rooftop units, a duct with a stack, and unit louvres / fan grilles. Units are boxes; that is acceptable at this distance. |
| Entrances & street | 5 | The one public entrance (double glass door, u -15.08..-13.27, plane v 2.40) is in the right place, at the foot of the pylon behind the recess, as in Street View. The recess paving sits on REF_terrain + 0.02. Walk to paving edge (v -0.10) is a 2 cm riser, and at the door the paving (3.438) meets the sill (3.45), so there are no steps, as in the photo. In the in-memory collider, +v rays from the walk at 0.05–1.8 m first hit the paving edge (5 cm), the paving surface, or the door / frame at v 2.34–2.40. Nothing blocks the way in u -14.9..-13.4. The lantern hangs at Z 7.2+ and the right pedestal's flank is at u -15.15. The service door in the east bay is flush with the sidewalk. Nothing collides on the public walk (collider tops `None` at v ≤ -0.3 along the whole front). |
| Ground contact | 5 | Every wall, pedestal and panel runs down to Z_BASE 2.73, below all terrain along the front (3.02–3.73) and behind (5.2–5.6). Paving and the door sill are 0–2 cm over the grade. Nothing floats, and no door is buried. |
| Model quality (web) | 4 | 3,072 / 60k tris. SHADOW 536 / 3k, COLLIDER 2,609 / 16k, 8 shared materials, `MAT_GlassDark` double-sided. Detail and sign objects are `cm_collide = 0`. No zero-area faces and no open massing edges. Against it: the recess soffit z-fights with the massing underside over about 10 m² (defect 1), plus several small same-material coplanar pairs (defect 5). |
| Signs | 5 | Six 2-tri `SIGN_` panels, each with real wording, and nothing in front of any of them. `SIGN_1` (band, v -0.105, 5 mm proud of the band face) is the incised inscription, legible in the photo. The others are `SIGN_2` (door-head plate), `SIGN_3` `4607` and `SIGN_4` `A` (right pedestal; the `A` is visible in the photo), `SIGN_5` `B` and `SIGN_6` `NO ACCESS`. NOTES drafts the `data/signs.json` styles (roman / carved for the inscriptions). The integrator must copy them. |
| Neighbours / integration | 3 | forbes_4609's committed `M_PartyWall_W_*` fillers stand inside our volume and fill the light court (defect 3). The west slot shows from the street (defect 2). Union Grill stops 0.1–0.4 m short of our rear wall at the east end (defect 7). None of these is a modelling error in this hero. |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.048 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 1.199 m | ≤ 1.0 ✘ (DSM smear at the 1 m step and unit edges, see Scale) |
| roof_bias_median | -0.045 m | |
| iou_lidar_tolerant | 0.5093 | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ (1.0 without neighbour cells) |
| iou_lidar / iou_osm | 0.4163 / 0.7987 | |
| cells_lidar_only_beyond_1m | 475 | all neighbours / street furniture (`lidar_only.py`: 0 unexplained) |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| model_max_z / DSM max in footprint | 19.80 (pylon) / 21.3 | |

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The recess soffit z-fights with the underside of `M_Front`.**
- **Where:** `F_S_soffit` (MAT_CastStone, faces down at Z 10.88, u -21.45..-13.00, v -0.10..2.45) and the bottom face of `M_Front`
  (MAT_BuffBrick, also faces down at Z 10.88, from v 0.35 back). They overlap where `M_Front_Low` is cut back along the curved
  glass, from v 0.35 to the glass (v = 0.60 + 0.045 (u + 21.45)², up to 2.4 at the door). That is about 10 m² of
  ceiling over the recess, around world (-240, -48.5). `audit.txt` same-facing list: 4.66 + 0.75 + 0.68 + … m², pair
  `M_Front` / `F_S_soffit`. `st_recess.png` shows the streaks on the band soffit.
- **Fix (`src/facades.py`):** emit the soffit 1.5 cm lower (`Z_SOFF - 0.015`) and keep the curtain-wall, entrance and column
  heads meeting it. Or, when `M_Front` is split at Z_SOFF, cut its lower face back to the `M_Front_Low` outline, so no
  massing face lies in the recess ceiling. Re-run the coplanar check.

**2. The Starbucks junction shows a grey stucco strip and an open notch.**
- **Where:** `M_Fill_W` (MAT_StuccoGrey, u -23.85..-22.43). Its south face at v 0.02, u -23.08..-22.64, Z 2.73..16.00, is the
  first surface hit from the sidewalk at u -22.7 / -22.9 (`audit.txt` "Front planes at the junctions"). Above 16.00 nothing
  closes the 0.44 m slot up to our pier cap (17.76) or the Starbucks cornice (18.76). World about (-246.3, -50.5).
  `slot_w.png` / `st_front.png`: a 0.44 m grey strip from the sidewalk to Z 16, with sky showing above it.
- **Evidence:** pano `QOiImORoF0or…`, zoomed on the junction. Stern's buff brick pier runs into the shaded east return of the
  Starbucks stone front. There is no grey strip and no gap, and the Starbucks cornice end sits against the top of our pier.
- **Fix (`src/massing.py` / `src/facades.py`):**
  - Give `M_Fill_W`'s south face, and its first 0.5 m of side faces, MAT_BuffBrick. Or carry the west-pier skin of `F_S_skin`
    west to u -23.08 (the Starbucks east face) for v 0.02..0.5.
  - Raise the front metre of the filler (v 0.02..1.0) to 17.70 under the pier cap, so the notch closes. The slot has no roof
    returns, and the cell (-246, -47) already reads 17.83 (Starbucks parapet), so this should lower that residual, not add a
    model-only cell. Re-run `hero.mjs verify`.

**3. Integration: forbes_4609's party-wall fillers fill the light court and overlap our east wall.**
- **Where:** in `forbes_4609` (committed 8a95d9b, `public/models/forbes_4609.glb`):
  - `M_PartyWall_W_Slope`: u -8.12..-8.04 at v 5.3, top 10.19;
  - `M_PartyWall_W_Main`: u -8.73..-8.04, v 5.3..20.35, top 10.28;
  - `M_PartyWall_W_Rear`: u -8.97..-8.73, v 20.35..26.15, top 6.76.

  They reach up to 0.9 m west of the party line, into our volume. In the 1 m light court (v 5.3..12.15, floor 7.50) they
  stand as a MAT_PaintedMasonry slab up to 10.14–10.28. Their east faces at u -8.04 are coplanar with ours
  (`M_Front_Low` 34 m², `M_Court` 33 + 9 m², `M_Rear` 28 + 23 m²; hidden below Pepper's roofs, but double surfaces).
- **Fix (forbes_4609 lane or the integrator, not this lane):**
  - Delete the three prisms in `blender/reference/forbes_4609/src/massing.py` (line 240 loop), then re-run forbes_4609
    verify, export and pack, and commit it together with this hero.
  - Before that, check that Pepper's own west face at u -8.05 is closed from its roofs (6.75 / 10.3) down to grade along
    v 5.3..12.15, because it becomes the east wall of our court between 7.50 and 10.3. If it is open, add a skin there.

### LOW

**4. The curtain wall has one transom too few above the pedestals.**
- **Where:** `F_S_curtainwall_detail`, `Z_TR = [Z_PED, 7.00, 8.30, 9.60]` in `src/facades.py` (~line 493): 4 rows of 1.30 m
  between 5.70 and the soffit 10.88.
- **Evidence:** pano zoomed on the glass between the west pier and the right column. Above the pedestal-top line there are four
  transoms below the band, so there are **5 rows** of about 1.04 m each. The brick base under the left glass ends about 1.3 m
  above the walk (≈ Z 4.8; the model has 4.55).
- **Fix:** `Z_TR = [Z_PED, 6.74, 7.78, 8.81, 9.85]`, and optionally `Z_BASEW = 4.75`. That adds about 100 tris.

**5. Small same-material coplanar pairs (seen only as faint flicker).**
- `F_S_soffit` / `F_S_skin` band underside, CastStone, Z 10.88, strips at v -0.10..0.35.
- `M_Pylon` east face / `M_Front` step face, BuffBrick, u -12.30, v 0.35..1.0, 4.2 m².
- `M_Pylon` west face / `F_S_skin`, BuffBrick, u -13.00, 2.0 m².
- `M_Fins_1/2` tops / `F_EB_skin` tube caps, WhitePanel, Z 19.10.
- `F_S_pedestals` / `F_S_paving` at u -15.15, under or at the paving top.
- **Fix (optional):** offset one face of each pair by 5 mm, or drop the hidden face.

**6. Uncertain: the light court and the slot.** These are inferred and correct to the lidar. They are listed for the record, with no fix asked.
- The light court (u -9.10..-8.04, v 1.0..12.15, floor 7.50) is only 1 m wide at the back. In Google 3D it reads as a dark slit.
- The west slot (0.4–1.1 m wide, filler top 16.0) shows from above as a dark channel next to the Starbucks / craig_417 roofs
  (`slot_w_air.png`).

**7. Integration: there is a slot behind the rear wall at the east end.**
- **Where:** craig_413 (Union Grill) roof tops begin at v ≈ 27.0–27.3 for u -10..-8.5, while our rear wall face is at v 26.90.
  At u -22..-14, Union Grill meets our wall, and `M_Curb_S` runs 0.12 m into it at u -18.27.
- **Fix:** none in this model. If the slot is visible from the air, craig_413 can extend its roof south to v 26.92.

## Entrances check (NOTES "Entrances" vs model vs Street View)

| Entrance | NOTES | Model | Street View | OK |
|---|---|---|---|---|
| Main door | u -15.08..-13.27 + sidelight to -13.00, plane v 2.40, sill 3.452, no steps | `F_EN_entrance` / `F_EN_detail` at v 2.32–2.40, Z 3.43 up; paving 3.438 at v 2.3; collider stops the player at v 2.34–2.40 | double aluminium glass doors behind the right pedestal, at the foot of the pylon, flush with the walk | ✔ |
| Service door | u -9.72..-8.92, v 0.92, flush | white panel door with the `NO ACCESS` plaque (`SIGN_6`); collider face at v 0.92 | white panels at the base of the east bay | ✔ (low confidence that it is a door, as NOTES says) |

## Hand-offs for integration

- **Signs:** copy the `data/signs.json` block from NOTES.md ("Signs").
- **Manifest:** hide way/172661098 and pass the NOTES `--accept-iou` reason.
- **forbes_4609 fillers:** delete them (defect 3).
- **Landscape:** two bike racks at about u -20.5 / -17.5, v -1.2, and the no-parking sign post at about u -18.8, v -1.4. Both are
  seen in the pano.

## Fixes after review (export pass, 2026-12-13)

All fixes are in `src/facades.py` (re-runnable; backup of the reviewed version in `src/facades_preexport.py.bak`), re-run headless,
saved. `massing.py` is unchanged.

1. **Recess soffit z-fight (medium): fixed.** `F_S_soffit` is now emitted at `Z_SOFV = Z_SOFF - 0.015` (10.865), 15 mm under
   M_Front's underside. The band box now starts at 10.865 too and drops its own underside (`"FTL"`), so the soffit is the only
   down-facing CastStone face there (this also clears the soffit / band-underside pair from defect 5). The curtain wall, mullions,
   columns, stubs, lantern rods and entrance glass still run to 10.88, so they meet the soffit with no gap.
2. **Starbucks junction (medium): fixed.** `M_Fill_W` is split at v 1.00. The front metre is the new `M_Fill_W_Front`
   (MAT_BuffBrick, top 17.70 under the pier cap at 17.70-17.76), so the buff west pier runs straight into the Starbucks east return,
   with no grey strip and no open notch. The rest of the filler stays MAT_StuccoGrey at 16.0. The worst slot cell (-246, -47)
   is at v ≈ 3.5, behind the raised front metre, so it still reads 16.0 vs 17.83 (DSM smear off the Starbucks parapet, as before).
3. **forbes_4609 party-wall fillers (medium, integration): not in this lane.** This lane may not edit forbes_4609. The integrator /
   forbes_4609 lane must delete `M_PartyWall_W_Slope / _Main / _Rear` (blender/reference/forbes_4609/src/massing.py, ~line 240),
   check that Pepper's west face at u -8.05 is closed from its roofs (6.75 / 10.3) down to grade along v 5.3..12.15, then re-run
   forbes_4609 verify / export / pack. Noted in the manifest `note`.
4. **Curtain-wall transoms (low): fixed.** `Z_TR = [5.70, 6.74, 7.78, 8.81, 9.85]` (5 rows of ~1.04 m) and `Z_BASEW = 4.75`.
5. **Small coplanar pairs (low): partly fixed.** The soffit / band underside pair is gone (item 1), and the big tube fins' caps now stop
   at 19.095 under the fin-wedge tops. The remaining pairs (pylon / M_Front step at u -12.30, pylon / F_S_skin at u -13.00,
   pedestal / paving at u -15.15) are same-material, same box-UV brick or stone faces, so they render identically. Left as they are.
6. **Union Grill slot (low): no change** (nothing in this model; craig_413 can extend its roof to v 26.92 if it shows).
7. **Light court / west slot (uncertain): no change**, as the review asked.

Re-run `node scripts/hero.mjs verify forbes_4607_stern --accept-iou "<NOTES waiver>"`: ok, gate_missed []. Roof median 0.048 m,
p95 1.199 m, bias -0.045 m, IoU tolerant 0.5093 (waived), model-only cells 0, cells compared 134. targets_missed: IoU (waived) and
p95 (the DSM-smear cells explained above). `hero.mjs stats`: 3,178 tris, 55 objects, 8 materials, SHADOW 548 / 3000,
COLLIDER 2,719 / 16000, not collapsed, six signs; ok. Export and pack (`--glass-id`): `public/models/forbes_4607_stern.glb` 123.1 kB,
8 meshes / 8 primitives, 3,166 tris, 8 materials, COLLIDER 2,714, SHADOW 543; pack.json ok. Manifest `data/heroes/forbes_4607_stern.json`
(cmu: false, hideProcedural [], 3 viewpoints).
