# Central Catholic High School (main building, 1927): independent fidelity review

Reviewer pass 3, 2026-12-03 (resumed run; massing and facades were already built). I reviewed the model only and changed
nothing. The .blend was never saved: the audit and the renders ran from scratch scripts outside the repo (Blender `-b`,
no `save_mainfile`). Every render batch and both Chrome sessions held a `render-lock.mjs` slot.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are grid G from NOTES.md (TH = 5.1°, +v = the
Fifth Ave front): `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`.
Model: `CENTRAL_CATHOLIC` in `blender/central_catholic.blend` (213 mesh objects, 20,415 tris, 8 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify central_catholic` and `hero.mjs stats central_catholic`, re-run by me: identical to the facade pass.
- A world-space audit of all 213 objects: G-frame bounds, materials, `cm_collide`, `text`, zero-area / smooth faces
  (none), material culling flags, the lowest vertices of every grade-bearing object against the bilinear DEM, door sills
  against the DEM 0.8 / 1.2 / 2.0 m outside, and a coplanar scan between objects (BVH nearest ≤ 5 mm, |n·n'| > 0.999).
- Raw lidar points (`src/_pts.npy`): a radius profile of the lantern, and a search for a chimney at the wing's N end.
- WORKBENCH renders in `renders/review/rv/`: top-down, 8 obliques (headings 0–315°, 115 m out, 75 m up, target
  (−8, 192, 12)), the Sep 2026 Street View spot on Fifth Ave (h180, up 15°, fov 75), the Dec 2016 photosphere at the
  E lot (h215), E and W gables head-on, the wing S gable from the lower lot, the Quad from the SW, the portal, and the
  tower top. The E gable and Fifth Ave views again in EEVEE.
- Google Maps 3D (viewed only, nothing saved): top-down at 95 m, obliques looking S (from Fifth Ave), N (from the
  football field), E (from Residence on Fifth), and a low oblique of the wing's S gable from the lower lot.
- Google Street View (viewed only, nothing saved): Sep 2026 on Fifth Ave at the portal (h180, plus a zoom on the tower
  top), and the Dec 2016 photosphere at Fifth Ave / the E lot (h215, zoom on the E gable).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Gate passes: IoU tolerant 0.9612, roof median 0.151, p95 0.309, bias −0.148, 0 model-only cells, model max 53.6 against DSM 52.69 (spire tip). Two targets missed narrowly (IoU < 0.97, median > 0.15). The explanations in NOTES hold: the lidar-only clusters are the Quad tree, the white tent (visible in Google 3D along the wing W wall), shrubs and steps. I found no building returns the model misses (no chimney at the wing's N end: nothing above 6.6 m at u 8–10.9, v 193–198). Against the raw points the main / wing / tower roofs sit at ±0.001. |
| Massing | 4 | Google 3D top-down and obliques match: the 72 × 20 m slate gabled block with pinnacled end gables, the central tower with its steep hip roof (ridge along v), the four round turrets with cones, the long S wing with its gable and pinnacles, the round stair turret and cross gable on the wing's E side, and the flat SE annex. The lantern is a solid 2.3 m prism that reads as a chimney (defect 3). |
| N facade (Fifth Ave) | 4 | Street View Sep 2026 head-on matches closely: 6 + 6 window strips with two lites, blue spandrels at two floor lines, stone pier caps at the parapet, pairs of round-headed raised-basement windows, the 3-light pointed tower window, the stone shield panel under the tower roof, the louvred dormer in the roof face, the stone frontispiece with side pinnacles, the Tudor-arched doors in two pairs with the "A" plate, and the top flight of steps. Not modelled: the diaper brickwork on the turrets (accepted, needs a texture) and the multi-order stone arch around the tower window. |
| S facade (the Quad) | 4 | Google 3D from the S: the same 6 + 6 strip rhythm, the tower's rear 3-light window with the stone panel above, the SW / SE turrets. The Quad door under the tower window is hidden by trees in every view (assumption, acceptable). |
| W / E gable ends | 2 | Each end has a pair of tall brick buttresses flanking the central lancet, up to about z 17 with stone weatherings. The model has only the weathering caps, as floating stone "tablets" (defect 1). The E gable has no cross on its apex; its cross sits on the gable face below it (defect 4). The E vestibule is a stone frontispiece in reality, brick in the model (defect 6). The lancets, the corner pinnacles, the W porch and the E landing with steps are right. |
| S wing | 2 | Google 3D low oblique of the S gable: a stone tabernacle niche high in the centre, two short buttresses flanking a stone-framed central entrance with a small pointed window over it, groups of small windows either side, and shouldered (stepped) gable copings. The model has one large 3-light window and a small door in a plain triangular gable (defect 2). The wing's E / W walls (tall pointed windows over small lower windows, buttresses) could not be confirmed: the W wall is under the tree and the tent, the E wall is too oblique in the 2016 photosphere. |
| Roofs | 4 | Grey slate with copper ridge and hip caps flush with the lidar ridges, four tower-roof dormers, slate turret cones with finials, pinnacle caps. Lantern shape (defect 3). |
| Ground contact | 5 | Every grade-bearing massing and skin object reaches 0.8–5.5 m below the DEM. Door sills against the DEM 1.2 m outside: Quad tower door −0.04, W porch +0.03, wing S door +0.02, stair entry +0.08. The portal (+1.52) and E vestibule (+0.94) doors open onto their modelled landings and steps. The raised-basement window sills sit 0.1–1.5 m above grade, as in Street View. Nothing floats or is buried. |
| Model quality (web) | 4 | 20,415 / 60k tris, exactly 8 materials (the pack's mesh limit, so no material can be added), glass naming ok (`MAT_Glass`, `MAT_SpandrelGlassBlue`), `SIGN_1` is a 10-tri panel with `text` "A" and `cm_collide = 0`, SHADOW 1,002 / 3,000, COLLIDER 12,053 / 16,000, `ok: true`. Opaque materials are backface-culled, only `MAT_Glass` is double-sided. No zero-area or smooth faces. The coplanar scan finds no same-facing overlaps beyond five 0.1 m² coping-end slivers, only enclosed opposite-facing contacts (tower top under the tower roof, link / lean-to party walls, cone and cap bases). |

## Lidar metrics

`hero.mjs verify central_catholic` (re-run 2026-12-03; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.151 m | ≤ 0.15 ✘ (DSM max-surface on the 0.495 slope; raw points ±0.001) |
| roof_residual_p95_abs | 0.309 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.148 m | |
| iou_lidar (raw) | 0.8728 | |
| iou_lidar_tolerant | 0.9612 | ≥ 0.97 ✘ (Quad tree, tent, shrubs, steps) |
| iou_osm | 0.9066 | (the OSM outline is 0.6–1.8 m off) |
| cells lidar-only > 1 m | 107 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 53.6 / 52.69 | |

`gate_missed` [] and `targets_missed` [iou_lidar_tolerant, roof_residual_median_abs], both explained. No `--accept-iou`
waiver is needed: the gate is 0.95.

Lantern profile from the raw points around the axis (u −7.85, v 208.4): a ring of returns r ≤ 1.44 at z 50–51 (the
cap), then r 0.75 at 51, 0.57 at 52, 0.45 at 53 (a slender spire). Nothing returns from z 42–49, which is expected for
vertical sides.

## Prioritized defects

### HIGH

**1. Both end gables are missing their pair of buttresses. The stone "tablets" flanking the lancet are the buttresses'
weathering caps, now floating on a blank wall.**
- **Where:** `F_Main_W_Trim` / `F_Main_E_Trim` (`CENTRAL_CATHOLIC_TRIM_DETAIL`), the two boxes at wall-u
  `uc ± 2.6` (G v 206.85 / 212.05), z 16.40–17.10, 0.07 m proud. They are built in `facades.py`, `gable_end()`, the loop
  commented "stone tablets flanking the lancet". The gable faces are at u −43.95 (W) and u 28.20 (E), centre v 209.45.
- **Evidence:** the Dec 2016 photosphere at the E lot (h215, zoomed) shows two tall brick buttresses either side of the
  lancet, about 2.6–3 m off its axis, each about 1.1 m wide. They rise from behind the vestibule to stone weatherings
  level with the upper third of the lancet (z ≈ 17, scaled between the lancet sill 10.8 and crown 20.75), with a set-off
  part way up. Google 3D from the W shows the same pair on the W gable. Head-on (`rv/rv_e_head_eevee.png`,
  `rv/rv_obl_h270.png`), the model shows two loose stone rectangles instead.
- **Fix** (`facades.py`, `gable_end()`):
  - Replace the tablet boxes with buttresses at wall-u `uc ± 2.6`, 1.10 m wide. Each is brick from `w.zbot` to 16.4,
    0.75 m deep up to a set-off at 10.8, then 0.50 m deep above it.
  - Add a sloped `LIME` weathering at the set-off (10.8 → 11.1) and at the top (16.4 → 17.1, back to the wall face).
  - The buttresses may run through the W porch / E vestibule roofs: the porches project 2.35–2.4 m and enclose them.
  - Leave them collidable (in the skin `mb`, not `trim`). That is about +60 tris per gable.
  - Remove or tie in the two corner ledges at z 21.56–21.86 (wall-u 0–1 and L−1…L). With no pier under them they read as
    floating shelves too. Either drop them, or run a 0.12 m corner pilaster from grade under each one.

**2. The wing's S gable has the wrong composition.**
- **Where:** `F_Wing_S_Gable` (3-light pointed window, u 17.41–20.53, z 6.90–13.02), `F_Wing_S_Door` (u 18.37–19.57,
  sill −1.87), `F_Wing_S_Skin` / `F_Wing_S_Trim`, and the gable `M_WingGableS` (v 155.2–156.0, apex 19.0). Built in
  `facades.py`, the `Wall("Wing_S", ...)` block after `wing_side()`.
- **Evidence:** Google 3D low oblique from the lower lot (camera about 40.4457, −79.9454, looking N). Scaled on the
  17.75 m gable width (≈ 15 px/m across) and on grade −1.9 → eave 14.2:
  - A Gothic stone **tabernacle niche** high on the centre line: a narrow pointed opening, about 1.0 m wide, in a
    pinnacled stone frame about 2.8 m wide, z ≈ 7.4–12.3. It is not a 3-light window.
  - Two **short brick buttresses** with stone caps at about u 15.4–17.0 and 21.1–22.6, up to z ≈ 4.4.
  - Between them, a **stone-framed central entrance**: a door at grade with a small pointed window over it (to
    z ≈ 3.9).
  - Outside the buttresses, groups of **three small square-headed windows** with stone lintels, about z −0.5…0.9, and a
    taller single window on the W side above them.
  - The gable coping **steps in at the shoulders** next to the pinnacles before rising to the apex. It is a shaped
    (Flemish) gable, not a plain triangle.
- **Fix** (`facades.py` wing S block, and `M_WingGableS` in `massing.py`):
  - Replace the 3-light `gothic_module` with a 1.0 × 4.9 m pointed niche: a `MAT_MetalGrey` dark recess 0.4 m deep, in a
    `LIME` frame with two small pinnacles.
  - Add the two buttresses (box + stone weathering, as in the wing side walls).
  - Make the central door a stone surround with a 0.9 × 1.6 m pointed window over it.
  - Add 3 + 3 small windows (`gothic_module(0.7, 1.2, None)`) either side.
  - Optionally give `M_WingGableS` 1 m horizontal shoulders at z 14.2 next to each pinnacle before the rake. The verify
    footprint is unchanged.
  - Confirm the window rows in Street View from the lower lot / Alumni Hall drive before building them. My only view
    was one 3D oblique.

### MEDIUM

**3. The lantern is a solid 10 m dark octagonal prism and reads as a chimney / smokestack.**
- **Where:** `M_Lantern` (octagon r 1.15, z 39.76–50.00, `MAT_MetalGrey` 0.17), `M_LanternCap` (r 1.40, 50.0–51.8),
  `M_Spire` (r 0.25, 51.8–53.6). Axis u −7.85, v 208.40 (world −26.34, 206.88). Built in `massing.py` (`cyl` / `cone`
  calls near line 228). See `rv/rv_tower_top.png` and `rv/rv_obl_h180.png`.
- **Evidence:**
  - Street View Sep 2026 (tower-top zoom) and Google 3D from the N show an open octagonal lantern / flèche, with tall
    openings on each face and a slender spire with a finial.
  - The raw lidar profile fits a flat cap (r ≤ 1.44 at z 50–51) under a slender spire (r 0.75 at 51 down to 0.45 at 53),
    not the model's 1.8 m cone with a thin pin.
- **Fix:**
  - Keep the r 1.15 shaft for the shadow / collider proxies.
  - In `facades.py` (ROOFS or TRIM_DETAIL, `cm_collide = 0`), cut or overlay a tall pointed opening on each of the 8
    faces, z ≈ 42.5–48.5, as a dark louvre panel recessed 0.12 m with `MAT_WhiteMetal` louvre bars (as on the tower
    dormers), plus a `LIME` / `MAT_MetalGrey` band at 49.6–50.0.
  - Reshape the top: a cap r 1.45 from 50.0 to 51.0, then a spire cone r 0.75 at 51.0 to an apex at 53.6. This keeps
    the model max at 53.6.
  - No new material: the 8-material budget is full.

### LOW

**4. The cross on the E gable is on the apex. In the 2016 photo the apex is plain and a dark cross is set on the gable
face below it.**
- **Where:** `F_Cross_E` / `F_CrossArm_E` (u 27.67–27.88, v 208.23–208.87, z 30.35–31.15), from `gable_end()`.
- **Evidence:** the Dec 2016 photosphere (h215, zoomed) shows no finial or cross above the stone coping at the apex. A
  slim dark cross sits on the brick about 2–3 m below the apex, on the centre line.
- **Fix:**
  - For E, replace the apex cross with a flat `MAT_MetalGrey` cross 0.05 m proud of the gable face, z ≈ 26.8–28.4, arm
    0.9 m.
  - The W gable could not be resolved in my views. Keep its cross only if the Nov 2020 W Street View the facade pass
    used shows it on the apex.

**5. The gable rakes show no stone coping head-on.**
- **Where:** `M_GableW` / `M_GableE`. `MAT_Limestone` is only on the top faces, so from the ground the rake reads as
  brick (`rv/rv_e_head_eevee.png`).
- **Evidence:** the E gable in the 2016 photo has a light stone coping band about 0.3 m deep along both rakes.
- **Fix:** add a 0.30 m-tall `LIME` strip, 0.05 m proud, along both rakes of each gable face (TRIM_DETAIL,
  `cm_collide = 0`), about 8 tris per gable.

**6. The E vestibule is a stone frontispiece in reality.**
- **Where:** `F_VestE_Skin` / `F_VestE_Trim` (u 30.00–30.48, v 207.25–212.30).
- **Evidence:** the 2016 photo shows a limestone gabled front with a pointed doorway and small corner pinnacles, rising
  slightly above its slate roof. The model has a brick front with stone raking strips.
- **Fix:** switch the porch front skin's material to `LIME` for `VestE` (`porch(..., m=LIME)` for that call), and add two
  0.25 m octagonal pinnacles at the front corners to 9.6. The W porch stays brick unless the W Street View shows
  otherwise.

**7. Shadow streaks in Blender renders only.**
- **Where:** thin dark diagonal lines on the E gable, the tower's S face and the ground, in WORKBENCH
  (`rv/rv_sv_east2016.png`, `rv/rv_quad_sw.png`) and in the facade pass's EEVEE `east_sv.png`. They are absent from
  `rv/rv_e_head_eevee.png`.
- **Evidence:** they are the stencil-shadow streaks Blender draws from open (non-manifold) trim shells such as
  `box(..., "FTDLR")`. The runtime casts shadows from `SHADOW_CENTRAL_CATHOLIC` (the massing), so the sim is not
  affected.
- **Fix:** none needed. Do not judge shading from these renders.

### Not defects / accepted

- The diaper (diamond) brickwork on the turrets, parapets and porch gables is not modelled (it needs a texture). It is
  the most visible missing detail from Fifth Ave, but it is out of scope for the material budget.
- The red-brown brick (not yellow, as the task note said) is confirmed in both Street View captures and Google 3D.
- The tent along the wing's W wall is fabric and stays out.
- The Fifth Ave lower flight, cheek walls, gate piers and garden wall are landscaping.
- `hideProcedural` stays empty: the only `building:part` (way/1010489886) is inside way/544174671. The Brother's House
  and Residence on Fifth are separate buildings.
- The manifest needs `"cmu": false`, as NOTES says.

## Fixes after review (export pass, 2026-12-03)

All fixes are scripted in `src/facades.py` and `src/massing.py` (pre-fix copies in `renders/review/*_preexport.py.bak`)
and rebuilt with one headless `facades.py` run. Check renders (EEVEE, under the render lock) are in `renders/review/fix/`
(`e_head`, `w_head`, `wing_s`, `lantern`).

1. **High: gable buttresses.** Done. The floating "tablets" are replaced on both gables by collidable brick buttresses
   at wall-u `uc ± 2.6`, 1.10 m wide (`gable_buttress()`): 0.75 m deep from grade to a set-off at 10.8, then 0.50 m deep,
   with sloped limestone weatherings at 10.8–11.1 and 16.4–17.1. They run through the porch / vestibule roofs. The
   floating corner ledges at 21.56–21.86 are dropped.
2. **High: wing S gable.** Done, built to the Google 3D low-oblique reading in this review: a 1.0 m pointed tabernacle
   niche (dark recess, z 7.4–12.3) in a limestone frame with a corbelled base, two side pinnacles and a crown finial. Below it,
   a limestone-faced entrance frame (to z 4.3, with a hood mould) holds the existing pointed door and a 0.9 × 1.6 m
   pointed window above it. Two short brick buttresses with sloped stone caps to 4.55 stand at `uc ± 2.85`. Outside them
   are 3 + 3 small square-headed windows (sill max(−0.5, grade + 0.6), head 0.9) under one stone lintel per group, and
   a taller 0.8 × 2.2 m window over the W group. Not done: the shouldered gable copings (optional;
   `M_WingGableS` is unchanged, so the verify footprint is too). The window rows were not re-checked in Street View
   from the lower lot. They follow the review's single 3D oblique.
3. **Medium: lantern.** Done. `M_LanternCap` is now a flat octagonal cap r 1.45, z 50.0–51.0, and `M_Spire` an
   octagonal cone r 0.75 from 51.0 to the 53.6 apex (massing.py; it matches the raw-point profile). The r 1.15 shaft
   is kept for the proxies. Each of its 8 faces carries a tall pointed opening, z 42.5–48.5, with a white frame, a sill
   and 11 white louvre blades over the dark shaft (`F_Lantern_Louvre0..7`, ROOFS, `cm_collide = 0`), and there is a
   limestone band at 49.6–50.0 (`F_Lantern_Band`). No new material.
4. **Low: E cross.** Done. The E apex cross is gone. A flat `MAT_MetalGrey` cross 0.05 m proud of the gable face, z
   26.8–28.4 with a 0.9 m arm, is now `F_Cross_E`. The W apex cross stays, as the facade pass's W Street View showed it.
5. **Low: rake copings.** Done. A 0.30 m limestone band 0.05 m proud runs along both rakes of each gable face (trim).
6. **Low: E vestibule.** Done. The `VestE` front skin and gable are limestone (`porch(..., m=LIME)`), with two 0.25 m
   octagonal corner pinnacles to 9.6 (`F_VestE_Pinnacles`, trim).
7. Blender-only shadow streaks: no change needed.

Every mesh keeps box-projected UVs (1 unit = 1 m; `box_uv` in `MB.mesh` and on the massing).

**After the fixes** (`hero.mjs verify`): `iou_lidar_tolerant` 0.962 (was 0.9612), `roof_residual_median_abs` 0.151,
p95 0.309, bias −0.148, `cells_model_only_beyond_1m` 0, `cells_lidar_only_beyond_1m` 105, model max 53.6.
`gate_missed` [], and the `targets_missed` are as explained above (vegetation / tent, the DSM on the sloped roof).
**Stats:** 22,280 tris, 230 objects, 8 materials, SHADOW 1,020 / 3,000, COLLIDER 13,035 / 16,000 (no collapse), ok.
**Pack** (`--glass-id`): `public/models/central_catholic.glb`, 594.6 kB, 8 meshes / 8 primitives, 22,270 tris,
2 glazing primitives (910 open / 1,618 punched tris), `ok: true`. The manifest is `data/heroes/central_catholic.json`
(`cmu: false`, `hideProcedural` [], 3 viewpoints, 5 sources).
