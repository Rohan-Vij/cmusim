# Rodef Shalom Congregation (Beit Kulanu), 4905 Fifth Ave: independent fidelity review

Reviewer pass 3, 2026-12-12. I did not build this model and I changed nothing in it: `blender/rodef_shalom.blend` was
only opened headless by scratch scripts that never save. `hero.mjs verify` and `hero.mjs stats` rewrote
`hero/verify.json` and `hero/stats.json` with the same values as the facade pass. Every render and the Chrome session
held a `render-lock.mjs` slot.

Frame L (NOTES.md): origin (160, 300) world, +5.05 deg; u ~east (Morewood Ave), v ~north (away from Fifth Ave),
z = NAVD88 - 272. Model: `RODEF_SHALOM`, 56 mesh objects, 18,264 tris, 8 materials. Not CMU (`cmu:false`).

Evidence used:
- `hero.mjs verify rodef_shalom` and `hero.mjs stats rodef_shalom`, both re-run.
- A scratch audit that changed nothing:
  - bounds of every object in frame L, materials and culling flags, `cm_collide`
  - signed volume and non-manifold edges per object
  - the lowest vertices of every object against the bilinear DEM
  - every door face's sill against the DEM 0.8 m outside it
  - a same-facing coplanar scan between objects (5 mm, < 3 deg)
  - the real `COLLIDER_RODEF_SHALOM` built in memory with `kit/proxies.build_all`. I cast rays down along 16 approach
    lines (sidewalk to door, 5 cm steps) to measure the risers, and cast rays forward at +0.5 m and +1.2 m to find
    what blocks the way.
- Lidar points (`src/_pts.npy`) binned along the sanctuary's wall tops (E, W, N, S), and across the dome foot at
  v -16.5 / -15 / -6 / +3.
- WORKBENCH renders with backface culling ON, REF hidden except the terrain, in `renders/review/`:
  - `top`, and `obl_h000`..`obl_h315` (8 obliques 130 m out, 80 m up, 35 mm)
  - eye-level views: `eye_front`, `eye_front_close`, `eye_se`, `eye_sw`, `eye_west_sanct`, `eye_dev`, `eye_dev_nw`,
    `eye_more`, `eye_lawn`, `eye_lot`, `eye_lot_ne`, `eye_service`, `eye_pavilion`
  - none of them show holes from culling
- Google Maps 3D, viewed only and nothing saved: top-down at ~126 m, an oblique from the south (tilt ~40 deg), and an
  oblique from the east looking west (h270, tilt 50).
- Google Street View, viewed only and nothing saved:
  - Fifth Ave in front of the portal (Sep 2026, h5)
  - Fifth Ave at the SE corner (Sep 2026, h330)
  - Devonshire St at the school entrance (Sep 2025, h95)
  - the north lot at the chapel (Nov 2020, h185)
  - Morewood Ave at the portico (Sep 2023, h265)

## Scorecard (1-5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median abs 0.07, p95 0.40, bias -0.01, model max 38.0 against DSM 37.9, 0 model-only cells. IoU tolerant 0.9317 misses the 0.95 gate. The waiver in NOTES (tree crowns hugging the walls, none inside the footprint, 0.972 without them) holds up: every `lidar_only_sample_xy` is just outside the walls under trees. But the DSM hides one large error: the sanctuary's east and west wall tops are up to 2.7 m too high (defect 1), because the steep dome right behind them fills those DSM cells. |
| Massing | 3 | Footprint, wings, hall, skylight, oval, chapel, canopy and dome proportions match Google 3D top-down. The squared dome with its large glazed hipped skylight is right. Wrong: the sanctuary's east and west faces are crowned by a segmental arched parapet, not the flat 25.6 ring (defect 1), and the corner piers rise to ~26.0. |
| Fifth Ave front (S) | 4 | Very close to Street View: segmental attic with the diamond frieze, archivolt and outer roll, the lunette's radial fan and concentric bars, keystone cartouche, coloured frieze band, aedicule with the menorah, three doors with grille tympana between decorated pilasters, pedestal blocks, side-bay slit windows and medallions. Wrong: the doors and tympana are orange oak but read near-black bronze (defect 3), and the lower sidewalk flight with its two extra handrails is missing (defect 8). |
| Sanctuary E / W faces | 3 | The three round-headed windows with mullion and transom under a giant arch, the band at 8.6-9.0 and the base course are right. The flat cornice and modillion row at 23.3-24.3 and the flat parapet are wrong: the real wall top follows a segmental arch, with corner piers standing above it (defect 1). |
| Dome | 3 | Profile and crown heights fit the lidar, and the green tile with the glazed hipped cap is right. The rib pattern is wrong: Google 3D shows 2 broad cream ribs per face (3 green panels) and very broad hip ribs. The model has 4 narrow ribs per face (defect 2). |
| Devonshire St school entrance (W) | 4 | Three round-arched oak doorways, two tall slit windows with glazing bars, two roundels, the raised centre block with its band, two flights with a landing, cheek walls and four handrails all match Street View Sep 2025. The arched glazed heads over the doors are much taller in reality (defect 5). |
| East wing, lawn, hall pavilion | 4 | The perforated block screen over the three-bay pavilion (red side doors, glazed centre) and the square windows in deep frames on the lawn faces match the SE Street View. The screen pattern is a regular grid (accepted in NOTES). |
| Morewood Ave portico (E) | 4 | Flat slab with a fascia on 8 square piers, three doors with transoms in the middle bays, high windows in the side bays: matches Street View Sep 2023. The doors are darker brown than MAT_DoorOak (acceptable). |
| North / chapel / lot | 3 | The three-storey north block, porte-cochere canopy on two brick piers, chapel cornice, pilasters and green vaults all read. The service door is half-covered by a base course (defect 4). The chapel vault axis is still a guess (defect 13). |
| Roofs | 4 | Copings, chimney cap, glazing bars over the hall skylight, RTUs, oval rotunda ring, chapel vault ribs. One coplanar coping on the portico (defect 9). |
| Ground contact | 4 | Every massing bottom is 1.0-3.7 m below the DEM, and facade skins are 0.15-0.60 m below it. Door sills: Hall pavilion +0.02 / +0.04, Morewood +0.01..+0.21 (porch floor), service door +0.05; the front (+0.56..+0.78) and Devonshire (+1.10..+1.42) doors sit on their landings. Nothing floats or is buried. In the sim, the north half (v > ~+16) stands beyond the terrain edge at y 320 (defect 6). |
| Entrances & street | 4 | All 6 entrances in NOTES are present and in the right places (checked in Street View for the portal, Devonshire, Morewood and the chapel). The collider walks pass at 15 of 16 lines, with the largest riser 0.28 m (front, first riser at u 6.9) and every walk stopping at the door plane. Devonshire runs 2.70 -> 3.09 -> 5 x 0.17 -> a 4.7 m landing -> 4 x 0.17 -> 4.45 sill. The front runs 0.14-0.28, then 3 x 0.145 to the 6.95 landing. The front handrails at u 8.75 / 12.45 collide but stand between the doors, which is correct. The service door is blocked by a 0.58 m lip (defect 4). |
| Model quality | 4 | 18,264 / 60k tris, 8 materials (pack limit), every material backface-culled and no holes in the culled renders. Glass naming ok (`MAT_GlassDark`, `MAT_SkylightGlass`). `SIGN_1` is a 12-tri note panel with `text` and `cm_collide = 0`. All massing signed volumes are positive. SHADOW 1,186 / 3,000. COLLIDER 15,714 / 16,000 leaves very little headroom (defect 12). Same-facing coplanar overlaps are small and mostly the same material (defects 9, 10). |

## Lidar metrics

`hero.mjs verify rodef_shalom` (re-run 2026-12-12):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.07 m | <= 0.15 ok |
| roof_residual_p95_abs | 0.40 m | <= 1.0 ok |
| roof_bias_median | -0.01 m | |
| iou_lidar (raw) | 0.8736 | |
| iou_lidar_tolerant | **0.9317** | gate 0.95 missed, target 0.97 missed |
| iou_osm | 0.9546 | |
| cells lidar-only > 1 m | 420 | |
| cells model-only > 1 m | **0** | 0 ok |
| model_max_z / dsm_max | 38.0 / 37.9 | |

`gate_missed` / `targets_missed`: `iou_lidar_tolerant 0.9317`. I agree with the waiver in NOTES. Every sampled
lidar-only cell lies just outside the walls under the trees on the east lawn, along Devonshire and on the Fifth Ave
lawn, and none is inside the footprint.

The worst cells are all small or already noted:
- the light well at u 13.6-15.4, v 32-34 (model 15.3, DSM 11.1)
- the M_Middle rooftop units (model 15.3, DSM 16.3-16.4)
- the RTU / parapet on M_EastWing3N near u 67, v 37 (model 11.95, DSM 13.0)
- one cell at u ~62, v ~24 on M_EastWing3 (model 12.85, DSM 15.07): a tree crown overhang

Defect 1 does not show in these metrics, because the steep dome fills the DSM cells next to the wall.

## Prioritized defects

### HIGH

**1. The sanctuary's east and west walls end in a flat 25.6 parapet. The real ones have segmental arched tops with
corner piers.**
- **Where:**
  - `M_SanctuaryParapet` E leg (u 23.8..25.1) and W leg (u -4.2..-2.9), v -18.8..7.8, z 24.25..25.60
  - the `M_Sanctuary` roof at 24.30, and the `M_Dome` foot at 24.2 near the E/W edges
  - `RODEF_SHALOM_FACADE_E` / `_W`: the flat cornice box at 23.60-24.30
  - `RODEF_SHALOM_TRIM_DETAIL`: the modillion row at 23.30-23.60, built in `facades.py` lines ~477-485
- **Evidence:**
  - Lidar points on the wall line (u 23.8..25.4 and u -4.4..-2.9), p50 per 1.5 m bin in v, the same on both sides:
    - v -16.0: 22.8
    - v -14.5: 22.5-22.9
    - v -13.0: 23.4-23.8
    - v -11.5: 24.4
    - v -10.0: 24.9
    - v -8.5: 25.3
    - v -7.0 / -5.5: 25.5-25.6 (crown)
    - v -4.0: 25.3
    - v -2.5: 25.0
    - v -1.0: 24.4
    - v +0.5: 23.7
    - v +2.0 / +3.5: 22.9
  - The corner bins (v -19..-17.5 and +5..+6.5) have p50 ~23.0 but max 25.8-26.0, so the corner piers are narrow
    (~1.2-1.5 m).
  - Behind the wall at the shoulders the gutter is at ~22.3 (u 23, v -15 and v +3). The dome face rises from it to
    26.6 at u 22.
  - The north wall top is flat by contrast: 25.2-25.4 from u -0.5 to 19, with corner piers 25.9-26.1.
  - Google 3D (oblique from the east) and Street View Sep 2026 from the SE corner both show the east face's crowning
    band bowing up over the three windows. At the shoulders, the dome's green haunches show above the lower wall. A
    corner pier stands up at each end.
  - The model is up to 2.7 m too high along ~2 x 7 m of each face, and its whole silhouette from Fifth Ave and the
    lawn reads as a flat box.
- **Fix** (`massing.py`, then `facades.py`):
  - Replace the E and W legs of the `M_SanctuaryParapet` ring with three parts:
    - **corner piers**, v -18.8..-17.4 and +6.4..+7.8, full 1.3 m depth, top 26.0. Make the N and S legs' corners
      26.0 too, or add 4 pier caps.
    - **an arched parapet slab**, v -17.4..+6.4, 1.3 m deep, base 22.3. Its top is the segment
      z(v) = 25.6 - (R - sqrt(R^2 - (v + 5.75)^2)) with R ~ 15.5 m, clamped at >= 22.9. That gives ~22.9 at
      v -14.5 / +3.0, 23.8 at v -13 / +1.5 and 25.6 at v -5.75, and 22.9 on the flat shoulders.
    - **the dome foot**, lowered on the E and W sides to ~22.4 at the outer line. The simplest way is to drop
      `Z_S_ROOF` (gutter) to 22.4 and prepend `(0.00, 22.40)` to `DOME_PROFILE`, so the existing points shift
      inward. The crown parapet hides the foot on the centre line.
  - Keep the N leg (flat 25.3-25.6) and the S leg behind the front as they are.
  - In `facades.py`, make the E/W cornice and modillions follow the arch: segment them like the front attic frieze
    (`attic_top()`), with the cornice top = z(v) - 0.0 and the modillions 0.3-0.6 below it. Put them in
    `TRIM_DETAIL` to keep the collider under budget. Cap the corner piers (they now reach 26.0).
  - The giant arch ring (springing 17.2, extrados 23.4) stays under the crown.
  - Re-run `hero.mjs verify`: p95 should drop and nothing should go model-only.

### MEDIUM

**2. The dome rib pattern: the model has 4 narrow ribs per face. The real dome has 2 broad ribs per face and very broad
hips.**
- **Where:** `RODEF_SHALOM_ROOFS`, built by the `rib()` loop in `facades.py` (`for f in (0.0, 0.2, 0.4, 0.6, 0.8)`,
  half-widths 0.24 hip / 0.15 field).
- **Evidence:**
  - Google 3D top-down shows a cream X of hips plus 2 cream ribs on each face, dividing it into 3 green panels. The
    oblique from the east shows the same.
  - The hip ribs are about 1.2-1.5 m wide at the foot and taper toward the crown. The field ribs are about 0.6-0.8 m.
  - In the model, at 30-100 m the dome reads as finely striped. The real dome reads as large green panels framed by
    cream.
- **Fix:** loop `f in (0.0, 1/3, 2/3)`; hip `half` 0.65 at the foot tapering to 0.3 at the crown (scale `half` by
  `1 - 0.5 * k / (len(rings) - 1)`); field ribs `half=0.35`. This also removes about 40 % of the rib triangles.

**3. The front doors are orange oak. The real leaves and tympanum grilles are dark bronze / near-black.**
- **Where:**
  - the `MAT_DoorOak` faces knifed into `M_Front` at v -27.80, u 5.65..8.15 / 9.35..11.85 / 13.05..15.55, z 6.95..10.20
  - the oak tympanum panels at z 10.20..10.75
  - the oak parts of the grille tympana in `RODEF_SHALOM_WINDOW_DETAIL`
- **Evidence:** Street View Sep 2026 head-on and zoomed: the three leaves are almost black, and the grille tympana
  are dark too. This is the building's main view, and in the model the doors are its most saturated element.
- **Fix:** give those faces and parts `MAT_RoofMembraneDark`, which is already one of the 8 materials. The material
  count stays 8, and the collider keeps the leaves because they are part of the massing face. Leave the Devonshire
  doors on oak: Street View shows real oak there.

**4. A base course runs across the north-lot service door and blocks it.**
- **Where:** `water_table(FN, fNb, S("N", 53.8), S("N", 28.0), 0.6, proj=0.10)` in `facades.py` (the north block,
  v 51.0). The door pane is `MAT_DoorOak`, u 43.9..45.7, z 5.15..7.50 (`k == 5`). The band covers z 5.10..5.70 and
  projects 0.10 m across the bottom 0.55 m of the door.
- **Evidence:**
  - `renders/review/eye_service.png`: the door is cut off by the band.
  - The collider walk at u 44.8 rises 0.584 m at v 51.10, and the +0.5 m forward ray hits at (44.80, 51.10, 5.61),
    so the door can't be reached.
- **Fix:** split the call around the door: `water_table(FN, fNb, S("N", 53.8), S("N", 45.8), ...)` and
  `water_table(FN, fNb, S("N", 43.8), S("N", 28.0), ...)`. Optionally add a 0.1 m concrete stoop under the door.

**5. The Devonshire doorways' glazed arched heads are far too short.**
- **Where:** `facades.py`, school entrance block: transom pane `semi(dc, 7.65, 0.95, 8)` (crown 8.60), the reveals
  `arch_ring(..., 7.65, ...)`, and the bars to `7.65 + 0.9 cos`. This is `M_WestWing` / `RODEF_SHALOM_FACADE_W` /
  `_WINDOW_DETAIL` at u -28.24, v 27.35 / 30.75 / 34.15.
- **Evidence:** Street View Sep 2025 head-on from Devonshire St.
  - The arched openings are tall: the oak doors fill only the bottom ~37 % of each one, and the leaded glazing above
    fills ~63 %.
  - The arch crowns reach almost the heads of the flanking slit windows (model 11.6).
  - In the model the doors fill 63 % and the crowns stop 3 m below the slit heads (`eye_dev.png`).
- **Fix:**
  - Keep the door leaves 4.45..7.05.
  - Run the transom glazing as straight jambs from 7.15 to a springing at ~9.6, then the semicircle (r 0.95), for a
    crown of ~10.55.
  - Extend the reveal rings (`z_jamb0=Z_WS`, springing 9.6) and the glazing bars to match. Add 2 horizontal bars at
    ~8.3 and ~9.6.
  - The roundels (14.3) and the band (12.9-13.2) stay as they are.

**6. Integration: the north half of the hero stands beyond the terrain.**
- **Where:** everything north of world y ~320, about v > +16..+20. That is the school wing's north part, the middle
  block, the north block, the chapel and the canopy, and most of the Morewood portico (`eye_lot`, `eye_more` and
  `obl_h135/180` show no terrain under them).
- **Evidence:** REF_terrain and the sim AOI stop at y 320 (NOTES "Read this first").
- **Fix:** nothing to change in the model. The integrate step must either grow the AOI and terrain north to at least
  y ~380, or accept that the hero's north half sits past the world edge, as the procedural building does today.
  Note it in the manifest.

### LOW

**7. The sanctuary corner piers are not raised above the parapet anywhere.** The lidar has 25.8-26.2 at all four
corners, against 25.6 elsewhere on the N side, and Street View from the SE shows a corner pier with an ornament
standing above the crowning band. Add 4 pier caps (~1.4 x 1.4 m, top 26.0) to the `M_SanctuaryParapet` corners.
This can be done together with defect 1.

**8. The front approach has a second, lower flight at the sidewalk that is neither modelled nor handed off.**
- **Where:** in front of the portal, about v -31..-34, u -1..22.
- **Evidence:** Street View Sep 2026 (zoomed on the steps).
  - The modelled upper flight (3-4 risers between the pedestals, 2 rails between the doors) leads down to the
    raised red-brick forecourt.
  - Below the forecourt, a separate flight of ~2 risers runs across nearly the whole frontage to the Fifth Ave
    sidewalk, with 2 more handrails.
  - The DEM rises 5.98 -> 6.23 over that strip, so today the collider treats it as a ramp.
- **Fix:** add it to NOTES "Landscape hand-off" (the forecourt step and its two rails belong with the paving), or model
  it as a `flight()` from the forecourt level down to the sidewalk.

**9. A coping top is coplanar with the portico roof (different materials).**
- **Where:** `RODEF_SHALOM_ROOFS`. `coping()` on `M_EastWing3` along its east edge u 73.92, v 18.4..36.0, top 12.85,
  is coplanar with the `M_EastPortico` top at 12.85 (MAT_TerraCotta on MAT_RoofMembraneDark, 1.87 m2).
- **Evidence:** the coplanar scan; it z-fights when seen from above.
- **Fix:** skip the coping on the edge that the portico covers, or more generally build copings to `ztop + 0.03`.
  The other coping tops are flush with their own roofs and overlap them by only 2 cm.

**10. Same-material coplanar overlaps.**
- **Where:**
  - `M_Chimney` and `M_RearUpper` west faces at u 2.00, v 11.3..13.6. They are visible above the west parapet,
    z 15.1..22.5.
  - `M_FrontBarrel` and `M_Front` tops at z 22.40, u -0.9..3.5 and 16.8..22.1.
- **Evidence:** both pairs are the same material, so the fight barely shows.
- **Fix:** move the chimney to u 1.95..4.60 (or `M_RearUpper` to start at u 2.05), and trim the barrel's flat
  wings to u 3.5..16.8, which NOTES gives as its extent.

**11. The front side-bay windows sit about 1 m too high.**
- **Where:** `FACADE_S`. Small windows at u 1.5 / 19.7, z 9.6..11.4.
- **Evidence:** Street View head-on. The slit windows sit level with the upper half of the doors (≈ 8.6..10.2), and
  the medallions sit about one window height above them.
- **Fix:** move the windows to z ~8.6..10.4, and the medallions down to match.

**12. The collider is at 15,714 / 16,000.**
Defects 1 and 2 add or reshape geometry. Keep the arched parapet in MASSING (it replaces the ring legs, net ~0 tris)
and the cornice / modillion segments in `TRIM_DETAIL`. Re-check `hero.mjs stats`. The rib change in defect 2 reduces
triangles, but the ribs are relief and are dropped from the collider anyway.

**13. The chapel vault axis is still uncertain.**
`M_ChapelVaultW/E` run along v. Street View Nov 2020 from the lot shows the west vault's ribbed long side with a
rounded end toward the entrance block, so the axis may run along v with a hipped/rounded north end, or along u. The
lidar is nearly flat (14.1 with a 14.9 spine). Keep the model as is unless a better view turns up. Possibly round the
vaults' north ends.

**14. The `SIGN_1` note panel shows as an off-centre tile.**
- **Where:** `SIGN_1`, u 8.3..9.3, v -28.22..-28.20 (0.40-0.42 proud), z 17.90..18.65, beside the keystone.
- **Evidence:** in `eye_front.png` it reads as a stray lighter tile left of the cartouche.
- **Fix:** centre it on the archivolt band at the springing level or the crown, and make it flush with the band
  face, or shrink it to 0.4 x 0.3 m. It stays a `(...)` note.

## Entrances (checked against NOTES "Entrances" and Street View)

| Entrance | Present / placed | Level | Walk (collider) |
|---|---|---|---|
| Main portal, 3 doors on Fifth Ave | yes; matches Street View | sill 6.95 on the landing | ok: risers 0.14-0.28 then 3 x 0.145; stops at v -27.80 |
| Devonshire school entrance, 3 arched doors | yes; matches Street View | sill 4.45 | ok: 5 + 4 risers of 0.17; stops at u -28.24 |
| Hall pavilion, 3 doors on the lawn terrace | yes | sill 6.34, grade +0.02..+0.04 | ok: flat; stops at v 6.20 |
| Morewood portico, 3 doors | yes; matches Street View | 6.22 porch | ok: one 0.16-0.20 riser at u 75.76 |
| Bet Tikvah chapel / porte-cochere | yes | 4.22 | ok: one 0.22 riser at v 72.15 |
| North service door | yes | 5.15 (grade +0.05) | **blocked** by the 0.58 base course (defect 4) |

## Fixes after review (export pass, 2026-12-12)

Scripts: `src/massing.py` and `src/facades.py` (backups `*_preexport.py.bak`). Re-run `facades.py`, which rebuilds the
massing in-process and saves. Check renders: `renders/export/{obl_se,obl_w,front,dev,service}.png`.

| # | Defect | Fix |
|---|---|---|
| 1 (high) | Flat 25.6 parapet on the sanctuary E/W walls | The ring `M_SanctuaryParapet` is replaced by flat S and N legs (`M_SanctuaryParapetS/N`, 25.6), four corner piers `M_SanctuaryPier{W,E}{S,N}` (1.4 m, top 26.0) and the segmental slabs `M_SanctuaryArchW/E` (`S_ARCH`: 22.9 at v -14.5 / +3.0, crown 25.6, R 15.53, base 22.3). `Z_S_ROOF` is now 22.4 and `DOME_PROFILE` starts at (0.00, 22.40), so the dome gets a vertical terra-cotta foot band behind the shoulders. On the facades, the corner pilasters run up to 25.75 with pier caps at 26.0, and the cornice and modillions follow the arch (TRIM_DETAIL). Lidar binned along both wall lines (p90, 1.5 m bins) now matches the model top within 0.05-0.2 m from v -17.75 to +7.75. |
| 2 | Dome ribs: 4 narrow per face | 2 field ribs per face at 1/3 and 2/3 (0.7 m wide), plus hips built as a strip on each adjacent face, 0.65 m per side at the foot tapering to 0.30 at the crown. Ribs went from 20 to 16 strips. |
| 3 | Orange-oak front doors | The 3 portal door panes use `MAT_RoofMembraneDark` (dark bronze), so there are still 8 materials. The Devonshire, pavilion and Morewood doors stay oak. |
| 4 | Base course across the north service door (0.58 m lip) | The water table on the north block is split at u 43.8 / 45.8. The door is clear down to its grade sill. |
| 5 | Short glazed heads on the Devonshire doorways | Doors are unchanged (4.45-7.05). The glazed jambs now run 7.15 to a springing at 9.60, with a semicircle of r 0.95 (crown 10.55). The reveal rings spring at 9.60, and horizontal bars sit at 8.30 and 9.60. |
| 6 | North half beyond the sim terrain | No model change. It is noted in the manifest `note`, and it is for the integrate step (grow the AOI north to y ~380). |
| 7 | Corner piers not raised | Done with #1. |
| 8 | Lower Fifth Ave sidewalk flight | Added to the NOTES landscape hand-off (forecourt step plus 2 rails); not modelled. |
| 9 | Coping coplanar with the portico roof | All copings now top out 0.03 above the roof they crown. |
| 10 | Chimney / barrel coplanar overlaps | `M_Chimney` west face is now at u 1.95. `M_FrontBarrel` is trimmed to u 3.5..16.8. |
| 11 | Side-bay slit windows too high | Moved to z 8.6..10.4. The medallions moved to 12.40-13.30, just above the 11.75-12.25 string course (lower would collide with it). |
| 12 | Collider headroom | The arched cornice is one segmented row in TRIM_DETAIL, the modillions are 0.18 x 0.30 sticks (dropped as relief), and the giant-arch rings and the portal's outer roll are in TRIM_DETAIL with their jambs kept as collidable boxes. COLLIDER is 15,886 / 16,000, exact (no decimation). |
| 13 | Chapel vault axis | Kept as modelled. No better view. |
| 14 | SIGN_1 off-centre tile | Now 0.8 x 0.5 m, flush (w 0.400-0.405), centred radially in the archivolt band at s = AC-1.5. Still a `(...)` note. |

After the fixes:
- `hero.mjs verify` (with `--accept-iou`, the tree-crown waiver from NOTES): iou_lidar_tolerant 0.9316, roof median abs 0.07, p95 0.40, 0 model-only cells, model max 38.0 / DSM 37.9.
- `hero.mjs stats`: ok. 18,500 tris, 8 materials, SHADOW 1,390 / 3,000, COLLIDER 15,886 / 16,000.
- Pack: 594.3 kB, 8 meshes / 8 primitives, 18,488 tris, `"ok": true`.
