# Music Building (University of Pittsburgh): independent fidelity review

**Round 1**, 2026-12-11. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b`
without saving. The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `pitt_music_building`).
Not a CMU building: **cmu:false**.

Plan frame from NOTES.md (TH 43.8°): `u = x cos + y sin` (NE along Fifth Ave), `v = −x sin + y cos` (NW, away from
Fifth); `x = u cos − v sin`, `y = u sin + v cos`. A plan heading h (0 = +v, 90 = +u) is a true bearing of h + 316.2°.
Model: `PITT_MUSIC_BUILDING` in `blender/pitt_music_building.blend`, 23 mesh objects, 13,174 tris, 6 materials, no `SIGN_*`.

Evidence used:
- `hero.mjs stats` and `hero.mjs verify --accept-iou "<builder's text>"`, both re-run now (verify.json is unchanged, ok true).
  The builder's `src/roofcheck.py` was re-run read-only for the pitched roofs.
- `renders/review/audit.py` → `audit.txt`: per-object extents against the DEM, massing manifold check, buried glass,
  coplanar faces across objects, and a lidar-only cell classification (`lidar_only.json`).
- `renders/review/float_check.py`: what lies under each chimney stack's 18.0 base.
- `renders/review/collider_walk.py` → `collider_walk.txt`: builds `COLLIDER_PITT_MUSIC_BUILDING` in memory with
  `kit.proxies.build_all`, profiles walk lines up the corner stair, through both loggia arches to the main door, to the
  terrace door, to the back vestibule and to the real rear door, and casts knee/chest rays on the terrace level.
- Headless WORKBENCH renders in `renders/review/` (`multi.py`): `top`, `obl000…obl315`, `fifth`, `fifth_house`,
  `corner`, `bellefield`, `ne_rear`, `lot_sw`, `lot_nw`, `loggia`, `stair`, `loggia_in`, `backdoor`, `addn_front`,
  `roof`, `roof_ne`, plus `roof_se_close.png` and `wing_chimney.png` (render_view.py).
- Google Street View, viewed only and nothing saved: Nov 2024 at 4337 Fifth Ave (head-on across Fifth), Nov 2024 at
  101 N Bellefield Ave (Fifth x Bellefield corner), Nov 2024 at 119 N Bellefield Ave (Bellefield side), Nov 2020 in the
  Pitt parking lot (SW side of the addition, heading 46°) and Nov 2020 behind the building (rear, heading 135°).
  Google Maps 3D oblique from the SE (heading 316°, 45° tilt).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.04 m, p95 0.15 m, bias +0.03, 0 model-only cells, model max 27.27 vs DSM max 26.97 (SW stack top; DSM cells average it). Pitched roofs against raw points: house median 0.10 / p95 0.96 without chimney points, addition 0.05 / 0.19. The tolerant IoU 0.872 misses only because of things outside the walls (audit: 108 multi-return tree cells, 16 "solid" and 13 low cells, 0 inside the footprint). I checked the waiver: the big street tree on Fifth in front of the addition and the Bellefield street trees are in every SV; the "solid" 15.3 m cells at u −279…−277, v 549–551 are the separate grey flat-roofed building behind the wing, visible in the Google 3D oblique. |
| Massing | 4 | House, 3.8 m forward addition, front gable, dormer, Bellefield wall gable between two stacks, NW block and the stepped rear wing all match the Google 3D oblique and SV. Two chimney stacks float above the wing roof (defect 1). |
| Fifth Ave front (SE) | 4 | Matches SV closely: a group of 3 round-arched windows plus 1 on the addition with voussoirs and colonnettes, cornice and parapet; on the house, the two-arch loggia, 5 second-floor windows, the 3-window attic band in the front gable, the 1-window dormer, the tall SE stack at the junction and the terrace wall. Minor: the opening under the dormer is modelled as a glazed door, but SV shows a leaded window whose lower part is hidden by the shrubs (defect 5). |
| Bellefield front (NE) | 5 | Bay counts agree with SV at 119 N Bellefield: ground floor side arch + 3 singles + a double + the wing window; second floor single, single, pair, single, single; the wall gable with a 4-window attic band and louvred vent between two flush stacks; one-window dormers at each end; the downspouts. Only the wing window is a double in the model and a single in SV (defect 6). |
| SW (parking lot) side | 2 | In SV this wall is plain buff brick, not rock-faced sandstone, with no moulded cornice: 12 high blanked panels in 4 groups of 3, a mid row of 6 openings (2 blanked), and 4 segmental basement windows. The model has a sandstone skin, a cornice and 10 small clerestory windows (defect 2). NOTES flagged this as assumed. |
| NW (rear) side | 2 | Buff brick in SV too. The stair/elevator box is right. But the back entrance is invented: there is no glazed vestibule with a canopy at u −289.7, and the real at-grade back door (SW of the stair box) is missing. The lidar block `M_BackPorch` is the upper landing of an exterior fire stair (defect 3). |
| Roofs | 3 | Slate planes, hips, ridge rolls, the NW deck, gable copings and corbelled stack caps read right, and the addition membrane is plain as the lidar says. But two stacks visibly hang in the air over the wing (defect 1), seen from Bellefield (`bellefield.png`, `ne_rear.png`, `wing_chimney.png`). |
| Entrances & street | 3 | The main entrance is very good. The corner stair has 11 risers ≤ 0.17 m (collider: 0.10 at the foot, then 0.17) from grade 9.43 to the 11.30 terrace. The level walk then crosses the top landing and goes through either arch, and the knee/chest rays stop on the door leaf at v 521.28–521.4. The rails are non-colliding, and the side arch's 12.2 parapet does not block anything. The terrace door is reachable on the level. But the rear entrance is wrong (defect 3). |
| Ground contact | 5 | Every skin runs 0.3–1.4 m under the DEM, with no buried glass (audit BURIED: none). Window detail starts ≥ 0.24 m above grade. The back landing is 3 cm over grade. |
| Model quality (web) | 4 | 13,174 / 60k tris, 6 shared materials, `MAT_Glass` the only glass, 15 massing volumes all closed with positive volume, 0 degenerate faces. SHADOW 478 / 3,000, COLLIDER 11,674 / 16,000. The coplanar pairs are almost all hidden (window caps inside reveals, skin backs against the massing). One faces the sky: the Bellefield wall-gable rake coping lies in the slate plane (defect 7). |
| Signage | 4 | No `SIGN_*`, which is right: the "University of Pittsburgh / Music Building" monument sign on the Fifth lawn is a landscape item. A few dark letters on the addition's NE return show in the corner SV, but they are not legible, so leaving them out is correct. |

## Lidar metrics (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.8724 | ≥ 0.97 ✘ (waived; the gate passes with `--accept-iou`) |
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.15 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 142 | all in the 6 m ring (audit: 108 tree, 3 crown, 16 solid, 13 low, 2 DSM-only; 0 inside) |

The waiver text is accurate. Keep it unchanged at export.

## Prioritized defects

### HIGH

**1. Two chimney stacks float 2.4 m above the wing roof.**
- **Where:** `massing.py` `CHIMNEYS` + `box(name, ..., z0=18.0, ...)`.
  - `M_Chimney_Wing` (u −279.5…−278.4, v 540.0…541.5, z 18.0–23.31) stands wholly over `M_Wing_E`, whose roof is at
    15.6. That leaves a 2.4 m gap under the stack.
  - `M_Chimney_NW_W` (u −286.1…−284.9, v 537.7…538.7) has its rear 0.6 m (v 538.1…538.7) past the house's rear wall,
    over `M_Wing_W` at 15.56–15.64. That part hangs 2.4 m.
  - `float_check.py` confirms that nothing else in the model fills either gap. It shows plainly in `wing_chimney.png`,
    `ne_rear.png` and `bellefield.png` (right end).
- **Fix:** give each `CHIMNEYS` entry its own base. Set `z0` to 15.45 for `M_Chimney_Wing` and 15.35 for
  `M_Chimney_NW_W`, just under the wing roof. Keep 18.0 for the others, which are buried in the house. The tops, caps
  and pots stay as they are. Re-run verify: the model-only count must stay 0. The stack plan does not change, so it
  should.

**2. The addition's SW (lot) and NW (rear) walls are buff brick with a different fenestration, not rock-faced
sandstone.**
- **Where:** `facades.py`, SW section `frS = Fr((-304.75, 545.45), (-304.75, 514.4))`: the 10 clerestory `window(...)`
  at 14.45, the `skin(..., STONE, SW)`, `band(... 11.05–11.22)`, `cornice(SW, frS, ..., 16.22)`. Also the "addition rear
  walls (and the stair / elevator box)" loop (skins and `cornice(NW, fr, ..., 16.22, big=False)`).
- **Evidence:**
  - SV from the Pitt lot (Nov 2020, heading 46°) shows the whole 31 m wall head-on: light tan/buff stretcher-bond brick
    with a plain flat brick parapet and a thin coping, with no cornice, base course or sill course.
  - High row: 12 panels in 4 groups of 3, all blanked with cream infill. Each is about 1.3 × 1.0 m with ~0.15 m
    gaps, from z ≈ 14.9 to 15.9, with a thin soldier sill.
  - Mid row: 6 openings about 1.6 × 1.6 m at z ≈ 12.2–13.8. Counting from the rear (NW) end, the 1st and 3rd are
    blanked with cream panels and the rest are 2-light sashes.
  - Basement: 4 segmental-headed windows about 1.8 × 0.9 m at z ≈ 9.8–10.7. The one nearest Fifth is a blank panel.
  - A red-brick planter, about 4 × 1 × 0.7 m, stands at the rear end.
  - The rear SV (heading 135°) shows the same buff brick on the addition's rear wall and on the stair/elevator box,
    with a window on the box's ground floor and a vent panel near its top.
  - Only the arcaded Fifth Ave front and its 3.8 m NE return are rock-faced sandstone.
- **Fix:**
  - Add the shared `MAT_BrickBuff` (ruskin_hall's value) as the 7th material. Put the SW addition skin, the addition
    rear-wall skins and the stair-box skins on it.
  - Drop the SW and rear `cornice(...)` calls and the 11.05 base band on these walls. Keep the stone coping at
    `PAR`–`PAR + 0.13`.
  - Replace the 10 clerestory windows with these openings, giving positions as s = 545.45 − v measured from the rear
    corner (±0.7 m, measured off the head-on SV):
    - High panels: groups centred at s ≈ 5.3, 11.0, 16.8, 22.7 (v ≈ 540.1, 534.5, 528.6, 522.8). Each group has
      3 openings of 1.3 × 1.0 at z 14.9–15.9, filled with a `MAT_TrimWhite` panel 0.1 m back from the face (no glass).
    - Mid openings: 1.6 × 1.6 at z 12.2–13.8, at s ≈ 4.5 (blank), 9.7, 12.3 (blank), 17.9, 22.7, 27.7. Use a
      2-light `sash` for the glazed ones and a cream panel for the blank ones.
    - Basement: 1.8 × 0.9 at z 9.8–10.7, at s ≈ 11.1, 17.2, 23.2 (glazed) and 29.2 (cream panel).
  - The red-brick planter goes to the landscape hand-off.
  - Tris drop (no voussoir rings, no cornice) and the collider stays well under budget.

**3. The back entrance is invented, and the real rear door is missing.**
- **Where:** `facades.py` "back entrance vestibule" block (`frBP`, `BP_S = 1.5` → u −289.7): `stone_door` with
  glazing and a transom, a canopy lintel slab (13.55–13.8, 1.1 m deep), skins on the three faces of `M_BackPorch`
  (u −291.2…−288.2, v 545.45…546.9, top 14.0), and a landing pad. NOTES Entrances table, row 3.
- **Evidence:**
  - SV behind the building (Nov 2020, heading 135°) shows the at-grade back door in the addition's rear wall,
    immediately SW of the stair/elevator box, at u ≈ −302.4 (±0.7).
  - The door is a pair of cream-painted solid leaves, about 1.8 × 2.2 m, with no glazing and no canopy. A louvred
    vent (~1.2 × 0.6) sits above it, at z ≈ 13.3.
  - It stands on a concrete landing about 0.3 m over the lot, about 2.6 m wide and 1.5 m deep, with 2 steps down on
    the NE side next to the box.
  - At the wing / addition corner (u ≈ −290) there is no vestibule. There is an exterior steel/timber fire stair: an
    upper landing in front of an upper-level door (sill ≈ 13.5) and flights running NE down to the lot.
  - The lidar block that `M_BackPorch` was fitted to (13.7–14.1) is that landing. `collider_walk.txt`
    (`real_rear_door`) confirms the model has only plain wall at u −302.4.
- **Fix:**
  - Delete the glazed vestibule, its canopy slab and its transom.
  - Keep `M_BackPorch` as massing only if needed for verify, and turn it into the fire-stair landing. One way: a
    `MAT_DarkBronze` deck u −291.2…−288.2, v 545.45…546.9 at 13.55–13.75 on four 0.1 m posts, a guard rail to 14.65,
    and a flight of 0.18 m risers running toward +u to grade, all in a `*_DETAIL` collection (`cm_collide = 0`). Add a
    solid dark door 1.0 × 2.1 in the wall at the landing (sill 13.6).
  - If `M_BackPorch` is removed, check that the 14.0 cells stay covered: the deck plus rail reach 14.65, but verify
    may then count them as lidar-only, which the waiver covers.
  - Add the real door on the addition's rear wall at u −302.4: a 1.8 m double door, `MAT_TrimWhite` leaves, opening
    z = landing top to +2.2. Above it, a 1.2 × 0.6 `louvre` at 13.0–13.6. Below it, a concrete landing (collides)
    2.6 × 1.5 at grade + 0.3, with 2 risers of 0.15 on its NE end.
  - Update the NOTES Entrances table, then re-run `collider_walk.py`. The `real_rear_door` line should rise ≤ 0.35
    per step and stop at the door plane.

### MEDIUM

**4. The wing's NE face and the rear of the wing are under-detailed.**
- **Where:** `M_Wing_*`; FACADE_NE/NW wing windows.
- **Evidence:** in the rear SV the wing is buff brick or stone in the same tone. It has the upper door served by the
  fire stair (defect 3), a ground-floor window under the stair and a small window beside it. NOTES' "possible rear
  wing entrance" off Bellefield is the same stair seen from the other side.
- **Fix:** cover it with defect 3's fire stair. No other change is needed.

### LOW

**5. The opening under the Fifth Ave dormer (u −285.45) reads as a leaded window in SV, not a door.**
- **Where:** `TDOOR = sH(-285.45)`, `stone_door(frH, SE, TDOOR, 1.0, FL, 13.35, leaves=1, transom=14.0)`.
- **Evidence:** in both the Fifth and the corner SV, the opening shows coloured or leaded glazing with a light frame
  from about z 12.3 up. The terrace wall and shrubs hide everything below that, so a door can't be ruled out.
- **Fix (optional):** make it a `window(frH, SE, hH, TDOOR, 1.0, 12.0, 14.0)` with a stone lintel. That also removes
  an unconfirmed entrance.

**6. The wing's Bellefield window is a single in SV, but the model has a double (v 539.9).**
- **Fix:** make it a single 1-over-1 of the house's ground-floor size, centred at v ≈ 540.0.

**7. The rake coping of the Bellefield wall gable is coplanar with the slate roof.**
- **Where:** audit `COPLANAR ('M_House','MAT_Slate','PITT_MUSIC_BUILDING_FACADE_NE','MAT_Sandstone')` at u −277.74,
  v 528.47, z 23.66, normal (−0.53, 0.55, 0.64).
- **Fix:** lift that `rake(...)` 0.02 m off the roof plane, or end it 0.02 m short of the plane, so the coping doesn't
  flicker from above.

**8. The slate reads light blue-grey in the renders, but dark brown-grey in SV and Google 3D.**
- **Note:** `MAT_Slate` is a shared value, so don't change it here. Flag it if other heroes show the same thing.

### Noted, not defects
- The street tree on Fifth, the Bellefield trees, the shrub row, the monument sign, the red-brick planter (defect 2),
  the lawn curb and the lot paving belong to landscape (NOTES hand-off).
- The loggia, the stair direction (rising SW along the front from the Bellefield corner) and the two handrails match
  the corner SV.
- WORKBENCH shadow acne on the loggia piers (`loggia_in.png`) is a render artefact, not geometry.
- The stair/elevator box's position and height (17.4) are consistent with the rear SV and the lidar.

## Fixes after review

All fixes are scripted in `src/massing.py` and `src/facades.py` (re-runnable; facades.py rebuilds the massing
in-process and saves). Pre-fix copies: `src/massing_prefix.py.bak`, `src/facades_prefix.py.bak`. Check renders in
`renders/fixes/` (lot_sw, lot_nw, reardoor, firestair, ne_rear, fifth_house).

| # | Severity | Status | What changed |
|---|---|---|---|
| 1 | high | fixed | `CHIMNEY_Z0`: `M_Chimney_Wing` base 15.4, `M_Chimney_NW_W` base 15.35 (under the 15.6 / 15.56 wing roofs); the others stay at 18.0. A down-ray check over each stack footprint finds no gap between any stack base and the roof under it. |
| 2 | high | fixed | `MAT_BrickBuff` (0.62, 0.52, 0.38, ruskin_hall's value) added as the 7th material on the addition's SW skin, its rear walls and the stair box. SW and rear cornices and the SW base band dropped; stone coping kept at PAR. SW openings as measured: 4 x 3 cream blank panels 1.3 x 1.0 at 14.9-15.9 (groups at s 5.3 / 11.0 / 16.8 / 22.7) with brick soldier sills; mid row 1.6 x 1.6 at 12.2-13.8, s 4.5 (blank), 9.7, 12.3 (blank), 17.9, 22.7, 27.7, the glazed ones as 2-light sashes; basement 1.8 wide to 10.7 (sill max(9.8, grade + 0.12)) with segmental brick arches at s 11.1, 17.2, 23.2 and 29.2 (blank). The last 0.6 m by Fifth is the stone front's return. The stair box got a ground-floor window and a vent on its lot face. The planter went to the landscape hand-off. |
| 3 | high | fixed | The vestibule, transom and canopy are gone, and `M_BackPorch` is no longer a massing volume. It is now a steel fire-stair landing on the same plan: deck 13.55-13.75 on 4 posts, rails to 14.65, 18 risers of 0.176 running +u to grade at u -283.95, all `TRIM_DETAIL` (no collision), plus a solid dark upper door 1.0 x 2.1 at sill 13.75 in the addition rear wall at u -289.7. The real back door is at u -302.4: cream double door 1.8 x 2.2, sill 10.88, stone lintel, louvre 1.2 x 0.6 at 13.33-13.93 (moved up from 13.0 so it clears the lintel), and a colliding landing 2.6 x 1.5 at grade + 0.30 with a 0.15 step on its NE end. `collider_walk_after_fix.txt`: `real_rear_door` rises +0.32 onto the landing (under the 0.36 step) and is level to the door; the knee/chest rays stop at the door plane (v 545.45). `rear_door_via_ne_steps` rises +0.15, +0.15. |
| 4 | medium | fixed | Handled by #3. The upper door is on the addition rear wall behind the landing, since the wing's walls (14.1-15.6) are too low for a door at 13.75. The existing wing rear window at u -285.45 sits under the flight. The NOTES "possible rear wing entrance" is now noted as the fire stair. |
| 5 | low | fixed | The Fifth dormer-line opening is now `window(frH, SE, hH, TDOOR, 1.0, 12.0, 14.0)` with a transom bar at 13.35, a sill and a lintel. The terrace has no door. |
| 6 | low | fixed | The wing's Bellefield window is a single 1-over-1, 1.0 x 2.1 at 12.0-14.1, centred at v 540.0, with a 1.0 basement window under it. |
| 7 | low | fixed | The Bellefield wall-gable skin outline sits 0.03 under the slate planes, and so do the S dormer, the Fifth gable and dormer, and the NW-block top on the SW face. `audit_after_fix.txt` has no COPLANAR M_House/MAT_Slate pairs left. |
| 8 | low | not changed | `MAT_Slate` is a shared value. Flagged for the integrator. |

After the fixes, `hero.mjs verify --accept-iou "..."` gives roof median 0.04, p95 0.15, bias +0.03, model-only cells 0,
iou_lidar_tolerant 0.8718 (waiver unchanged), iou_osm 0.9145 and model max z 27.27. `hero.mjs stats`: 14,268 tris,
7 materials, SHADOW 466, COLLIDER 12,502 (kit budget 16k, not collapsed). Pack: 497.6 kB, 7 meshes / 8 primitives, ok.
