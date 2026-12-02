# Cohon University Center: independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model only and changed nothing. The .blend was never saved; every probe and
render ran from scratch scripts outside the repo, and the renders and the Chrome session held `render-lock.mjs`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are the building grid G from NOTES.md
(TH = −16.2°, u ESE, v NNE). Model: `COHON_UC` in `blender/cohon_uc.blend` (252 objects, 24,510 tris, 16 materials),
built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me (identical to `hero/verify.json` / `hero/stats.json`), plus:
  - a world-space face dump of every object, with:
    - a coplanar-overlap scan (same facing, plane offset ≤ 3 cm, different objects, overlap area by shapely)
    - a signed-volume check of every closed component (none inverted)
    - a DEM check under the lowest vertices of every object
  - raw-point profiles: the rotunda (radial, and binned along v inside r 7), the west-bar roof edge (binned along u),
    and the slot between `M_MidEast_S` and `M_SouthEast`
  - a proximity test of every `ROOF_MechUnits` box against taller massing walls
  - exposed wall heights of the gym S / W walls against their neighbours
- Blender WORKBENCH renders:
  - top-down, and 8 obliques (heading 0–315° every 45°, tilt 40°, 240 m, 35 mm, target (304.1, −161.2, 24))
  - eye-level cameras (1.6 m): Cut mid, Cut north end, Cut south end, Forbes, Forbes portal, Merson Courtyard,
    track side, tennis-court walk, service court, SE corner
  - a close aerial of the rotunda
- Published photos (Wikimedia Commons, viewed only; **put them in the manifest `sources`**):
  - "Carnegie Mellon Cohon University Center 2016 main entrance.jpg" (Dllu, CC BY-SA 4.0, 2016-06-08): the Forbes
    entrance portal, the vestibule and sign, the curtain wall, and the 2016 addition's west face
  - "Carnegie Mellon Cohon University Center 2016.jpg" (Dllu, 2016-06-08): the north pavilion from the NW, the
    addition, and the loggia
  - "Jared Cohon University Center at Carnegie Mellon University.JPG" (Dllu, 2015-10-01): the south pavilion and
    loggia from the SW
  - "University Center.JPG": the north pavilion, the loggia and the auditorium fly tower from the SW
- Google Maps 3D (viewed only): top-down over the rotunda, and obliques from heading 60 (WSW), 170/190 (N, Forbes),
  350 (S) and 255 (E).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median \|r\| 0.05 m, p95 0.32 m, bias −0.006, model-only cells 0, model max z 36.74 against DSM 36.85. The block heights and outlines agree with the Google top-down. One systematic miss: the west (Cut) eave and upper wall stand 1.0–1.2 m beyond the crisp lidar roof edge at u 289.0 (defect 3). |
| Massing | 4 | All the volumes read correctly from every Google oblique: the long bar with two gabled pavilions, the drum, the Wiegand hip with its monitor, the SE block with its south clerestory, the east rotunda, the 2016 addition and the portal frame. The worst verify cell (u 363.3, v −114.2, model 27.84 against 31.83) is a real slot: raw points between `M_MidEast_S` and `M_SouthEast` have a median of 27.98. |
| West (Cut) elevation | 3 | The giant two-storey openings, the attic 3-light groups and the pavilion west gables (slot, glazed bay on two slim columns, pediment window) match the photos. But the loggia is a 0.8 m relief, where the photos show a deep, walk-through arcade, and it sits outside the lidar line. The pavilion N / S faces are generic (defect 6). |
| Forbes / north side | 2 | The portal is correct in form (one pier at the west end, canopy slab at 28.0–29.3), and so are the vestibule, `SIGN_1` wording and height, and the two-storey curtain wall. But the portal and the band behind it are light warm-grey stone panels, not dark metal, and the addition's west face is a grey panel box plus a black box on pilotis, not a full curtain wall. This is the main entrance view (defect 2). |
| Merson Courtyard & rotunda | 3 | The courtyard is good: the two buff wings, the green bay windows, the concave bays, and the glazed portal and drum strips. The rotunda roof is wrong in pattern and height (defect 1). |
| Track side, south, service court | 3 | The gym east wall (blind panels, clerestory, glazed bay), the east rotunda and the service canopy all match. The gym S / W clerestory is missing on 3 m of exposed wall (defect 5). The SE clerestory is modelled as all glass where it is mostly metal (defect 8). |
| Roofs | 2 | The planes are lidar-true. But the rotunda has radial fins on a flat lid; 125 of 246 rooftop-unit boxes are DSM edge artefacts hugging taller walls; and the west-bar pyramid skylights became plant boxes. |
| Ground contact | 4 | Nothing floats. All massing reaches below the DEM. The doors are close: the Forbes vestibule is +0.13–0.19, the gym east door +0.00–0.05 and the Merson portal +0.08–0.10. The shop-window rows start 0.65 m up on a plinth, which is intended. `FAC_EastRotunda_W` is +0.31 at (380.2, −90.9) (low). |
| Model quality (web) | 3 | Budgets are ok: 24.5k tris, glass naming ok, `SIGN_1` with text, no inverted components, SHADOW 856 / 3,000. But one exact different-material coplanar pair (50.7 m² at 0.3 cm) and about 1,900 m² of glass 2–3 cm in front of opaque walls will flicker at range with the sim camera (near 0.1, far 4000, `src/main.ts:142`). The collider is 7,734 / 8,000, which is tight. |

## Lidar metrics

`hero.mjs verify cohon_uc` (re-run 2026-12-02; identical to `hero/verify.json`):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.05 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.32 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.006 m | |
| iou_lidar (raw) | 0.891 | |
| iou_lidar_tolerant | **0.9304** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.9398 | |
| cells lidar-only > 1 m | 926 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 36.74 / 36.85 | |

**IoU waiver: I endorse it, with one caveat.** I converted verify's lidar-only samples to G:

| World (x, y) | G (u, v) | What it is |
|---|---|---|
| (228, −223) | (281.1, −150.5) | SW of the south pavilion, tree |
| (262, −117) | (284.2, −39.3) | the Cut tree row in front of the bar |
| (298, −94) | (312.4, −7.2) | the Forbes plaza trees east of the portal |
| (340, −231) | (390.9, −126.9) | the east belt by the track |
| (313, −246) | (369.2, −148.9) | the south belt by the tennis courts |

All of these are trees outside the building, as NOTES says. The caveat: part of the improvement from 0.918 to 0.930
came from pushing the loggia and eave out over the Cut tree-row cells (defect 3). That is not evidence of anything.
After defect 3 is fixed the IoU will drop back to about 0.92, and the waiver text in NOTES still holds.

My own lidar checks:

- **Rotunda** (centre G (319.42, −108.76), world (276.4, −193.6)), raw points with z > 26:

  | r (m) | median z | p10 | p90 | reading |
  |---|---|---|---|---|
  | 0–7 | 33.5–34.05 | 32.5–33.0 | 34.45 | louvre field, **not** a flat lid at 34.64 |
  | 7–8 | 32.72 | 32.43 | 34.37 | well floor / gutter ring |
  | 8–9 | 33.63 | 32.46 | 34.55 | |
  | 9–10 | 34.52 | | 34.64 | parapet ring (top 34.6) |
  | > 10 | 27.75 | | | podium roof |

  Binned along v inside r 7, the field is a **sawtooth with a 2.0 m period**:

  | dv | median z |
  |---|---|
  | −6, −4, −2, 0, +2, +4 | 34.3 (peaks) |
  | peak +0.5 | 33.8 |
  | peak +1.0 | 33.4 |
  | peak +1.5 | 33.0–33.2 |

  So the roof is parallel strips running along u, each falling northward and then stepping back up. The max inside
  r 9 is 34.72, while the model's fins and cap reach 35.09.
- **West-bar roof edge** (v −130…−30, z > 20, binned in 0.5 m along u):
  - u ≥ 289.0: roof at 31.53 (n 166–1,311 per bin)
  - u 288.5: only 19 points, median 21.7 (trees)

  The eave edge is therefore at u ≈ 289.0–289.2. The model has `FAC_WestBar_W_Loggia` / `FAC_WestBar_W_Attic` at
  about u 288.4 and `FAC_WestBar_W_Eave` out to about u 287.95.
- **Gym S / W walls** (eave 30.8). Outside the `M_MechStack` stretch (u 357–363, top 30.29), the neighbours are
  `M_Podium_East` (27.84) along the S wall and `M_Podium_Spine` (27.89) along the full W wall. That is **2.9–3.0 m of
  exposed wall**, not the "< 1 m" NOTES assumes.

## Prioritized defects

### HIGH

**1. Rotunda roof: radial fins on a flat lid; the real roof is parallel sawtooth louvres in a recessed well.**
- **Where:**
  - `M_Rotunda` (flat top 34.64 over the full r 10.1)
  - `ROOF_Rotunda_Fins` (24 radial fins plus a 2.4 m oculus cap, top 35.09)
  - centre G (319.42, −108.76) = world (276.4, −193.6)
- **Evidence:**
  - Google top-down: a wide light parapet ring around about 7 parallel strips, aligned with the u axis.
  - Google obliques (headings 60, 350, 255): the same, sunk below the ring.
  - Lidar: see the table above. Verify's worst negative cell (277, −187) is model 34.64 against lidar 32.99.
  - The courtyard and every aerial view are centred on this drum, so the radial "wheel" is the most visible
    error from above.
- **Fix:**
  - In `massing.py` / `facades.py`, build the drum as a ring: wall to 34.64, ring top annulus r 8.5–10.1 at 34.64,
    and an inner floor at 32.5 (r < 8.5).
  - Add 7 sawtooth strips clipped to r 8.3, with ridges at v = cv − 6, −4, −2, 0, +2, +4 (and +6 if it fits). Each
    strip has a near-vertical face 33.0 → 34.3 facing −v and a slope from 34.3 down to 33.0 over the next 1.9 m in +v.
    Put `MAT_SkylightGlass` on the steep faces and `MAT_MetalRoof` / `MAT_Louvre` on the slopes.
  - Delete `ROOF_Rotunda_Fins` and the oculus cap.
  - Keep everything `cm_collide = 0` except the ring.
  - Re-run verify: the rotunda cells should drop from about +1.6 m to near 0.

**2. Forbes main entrance: wrong materials on the portal and band; the 2016 addition's west face is a curtain wall where
it is a grey-panel box plus a black box on pilotis.**
- **Where:**
  - `M_NorthTower` (portal pier and canopy, u 304.1–310.6, v −10.5…−5.7, `MAT_MetalPanelDark`)
  - `M_Podium_NorthBand` (`MAT_MetalPanelDark`)
  - `M_NorthAdd_WestParapet`
  - `FAC_NorthAdd_W_Glass_0` / `FAC_NorthAdd_W_Frame_0` (u 327.8, v −20.6…0.9)
  - `FAC_NorthAdd_Front_W_Glass_0` / `_Frame_0` (u 330.3, v 0.7…5.9)
- **Evidence:** "…2016 main entrance.jpg" and "…2016.jpg", plus the Google oblique from the north (heading 190):
  - The L-frame portal, its soffit, and the tower volume behind the curtain wall are clad in **light warm-grey square
    stone panels**.
  - Seen from the entrance plaza, the addition's west side is an **opaque grey-panel box with one large recessed
    dark-framed window**. At the Forbes end it is a **black-steel box with large windows, cantilevered over a dark,
    recessed ground floor on columns**.
  - The Forbes (north) face is dark glass and black steel, as modelled.
  - The two-storey slim-mullion curtain wall (`FAC_Podium_North_N_Glass_0`) is right.
- **Fix:**
  - New material `MAT_StonePanelGrey` (about 0.62, 0.61, 0.58; reuse the name across heroes) for `M_NorthTower`
    (including the soffit), `M_Podium_NorthBand` and `M_NorthAdd_WestParapet`.
  - Replace the W curtain wall of `M_NorthAdd` with grey panel plus one recessed window. That window is about
    6 × 5 m on the upper floor, `MAT_GlassDark` in `MAT_MullionDark`, about 0.4 m deep.
  - At the Forbes end (`M_NorthAdd_Front` W face and NW corner), use a `MAT_MetalPanelDark` box with a 2 × 2 grid of
    large lights over a ground floor recessed about 2 m behind dark columns.
  - Keep the Forbes N face as it is.

**3. West (Cut) loggia is a 0.8 m relief standing outside the lidar line; the real loggia is a deep arcade under the
eave.**
- **Where:**
  - `FAC_WestBar_W_Loggia` (piers + upper wall, D = 0.8 in `do_loggia`)
  - `FAC_WestBar_W_Attic`
  - `FAC_WestBar_W_Eave` (out to u ≈ 287.95)
  - `FAC_WestBar_W_Openings` (doors and shop windows on the massing wall, u 289.2)
  - `M_WestBar` (u 289.2–304.0, v −138…−21.8)
- **Evidence:**
  - Lidar: the roof edge is crisp at u 289.0, so the eave overshoots by 1.0–1.2 m. NOTES says this "improved verify",
    but by covering cells NOTES itself classifies as trees.
  - Photos 2015 / 2016 / "University Center.JPG": slender square piers flush with the upper wall; the doors and
    windows sit in deep shadow well behind them; people walk inside the arcade.
  - In the model's eye-level render from the Cut, the loggia reads as pilasters on a shop front.
- **Fix:**
  - Eave lip at u ≤ 289.1.
  - Piers and upper-wall face at u ≈ 289.4 (inside the lidar line).
  - Split `M_WestBar` into an upper slab (F + 7.6 to 31.56, u 289.2–304.0) and a ground block from u ≈ 292.5. The
    3.1 m depth is an estimate from the shadow depth in the photos; refine if a closer image exists.
  - Move the doors, shop windows and 2nd-floor windows to the recessed back wall.
  - Add a `MAT_CastStone` soffit at F + 7.6.
  - Keep the piers collidable, so the arcade becomes walkable.
  - Re-run verify, expecting `iou_lidar_tolerant` ≈ 0.92 (the waiver holds), and re-run stats for the collider.

### MEDIUM

**4. Half of the rooftop-unit boxes are DSM edge artefacts.**
- **Where:** `ROOF_MechUnits`. 125 of 246 boxes lie within 1.3 m of a taller massing wall whose top is above the box:
  - a ring of 21 around the rotunda drum (u 308–330, v −117…−97, tops 28.5–32.3)
  - about 60 along the `M_AudEast*` walls (u 330–342, v −55…−27)
  - 7 against the `M_SouthEast` N wall (u 334–342, v −115…−114)
  - about 20 against `M_MechPenthouse*` / `M_MechStack` / `M_MidEast*` (u 347–376, v −112…−93)

  The boxes are also axis-aligned in world XY (16° off the building grid) and staircased in 1 m cells.
- **Evidence:** Google top-down shows the podium around the drum essentially clear (a few small units). The
  `rotunda_above` render shows tall slim stacks hugging the drum and the step walls. DSM max-surface cells that
  straddle a taller wall pick up its top.
- **Fix:** in the mech-cell filter (`facades.py`, "rooftop mechanical" block):
  - Drop a cell when any block or drum with roof > own roof + 0.5 lies within 1.5 m of the cell centre
    (`t.has(u, v, 1.5)` for each taller `t` in `BL + CY`).
  - Build boxes in G (rotate the cells to the grid) and merge runs along u.
  - The real units by the gym and the AudEast annex will survive, because their cells are not at a wall.

**5. Gym S and W clerestory missing; about 3 m of exposed wall is blank.**
- **Where:** `M_Gym`:
  - S wall v −92.0, u 343.5–378.5: only `FAC_Gym_S_Eave`
  - W wall u 343.5, v −92…−49.3: only `FAC_Gym_W_Eave`
- **Evidence:**
  - The neighbouring roofs are 27.84 / 27.89 against eave 30.8 (see Lidar). NOTES' "< 1 m exposure" is wrong except
    at u 357–363 (`M_MechStack`).
  - Google obliques (headings 60 and 255) show the same dark clerestory band under the S and W eaves as on N / E.
- **Fix:** in `do_gym`, run the N / E clerestory (sill 28.05, head 30.19, 3-light windows at 4.2 m pitch, cast-stone
  sill belt) on S over u 344–357 and 363–378, and on W over the full length. Give it `cm_collide = 0`.

**6. Pavilion N and S faces are generic punched rows; the real faces follow the bar's language.**
- **Where:**
  - `FAC_NorthPavilion_N_R0/R1/R2_0` (v −12.5, u 284.6–307)
  - `FAC_SouthPavilion_S_R0/R1/R2_0` (v −146.9, u 284.6–304.2)
  - Currently 5 windows × 3 rows with cast-stone surrounds on a flush wall.
- **Evidence:** "…2016.jpg" (N face) and the 2015 photo (S face):
  - 4 bays between giant pilaster strips
  - ground storey: deep recessed openings (an open arcade continuing the loggia on the S pavilion)
  - 2nd storey: tall multi-pane windows with dark frames and no surrounds
  - top storey: a continuous band of paired windows between pilasters under a deep bracketed eave
- **Fix:** add a "pavside" style. Ground storey: 4 openings recessed ≥ 1.5 m (the S face as an open arcade). Middle:
  4 tall multi-light windows. Top: a paired-window band under the eave, the same module as `FAC_WestBar_W_Attic`.
  Add pilaster strips.

**7. Depth fighting: exact coplanar different-material faces, and about 1,900 m² of glass 2–3 cm in front of
walls.**
- **Where (exact, ≤ 1 cm):**
  - `M_Podium_North` (`MAT_BuffBrick`) / `M_Podium_NorthBand` (`MAT_MetalPanelDark`): **50.7 m² at 0.3 cm**, west
    face near world (291, −99, 27.6)
  - `M_NorthPavilion` / `M_Podium_NorthBand`: 0.6 m² at 0
  - `FAC_WestBar_W_Loggia` / `FAC_WestBar_W_Trim`: 2.5 m² at 0
  - `FAC_SouthEast_S_Bands` (Concrete) / `FAC_SouthEast_S_Tall_0` (CastStone): 2.3 m² at 0
  - `FAC_Podium_Portal_S_R0_0` (Glass) / `FAC_Portal_S_Entrance` (GlassDark): 5.1 m² at 1 cm
  - `FAC_NorthAdd_*_Frame_0` (CastStone) / `*_Glass_0` mullions: about 1 m² each at 1 cm
- **Where (2–3 cm, glass over opaque wall):**

  | Glass | Wall | Area |
  |---|---|---|
  | `FAC_NorthAdd_Front_N_Glass_0` | `M_NorthAdd_Front` | 238 m² |
  | `FAC_Podium_North_N_Glass_0` | `M_Podium_North` | 178 m² |
  | `FAC_SouthEast_S_Tall_0` | `M_SouthEast` + Clerestory | 161 m² ×2 |
  | `FAC_WestBar_W_Attic` | Loggia | 146 m² |
  | `FAC_WestBar_W_Openings` | `M_WestBar` | 142 + 17 m² |
  | `FAC_NorthAdd_W_Glass_0` | | 114 m² |

  Every `*_R*` window row adds 3–45 m² each.
- **Effect:** with near 0.1 and 24-bit depth, the step is about 2.4 cm at 200 m, so the windows and curtain walls
  shimmer from across the Cut, from Forbes and from the air.
- **Fix:**
  - Inset `M_Podium_NorthBand` by 0.05 m or delete its coincident W face. Same for the small exact pairs (drop the
    hidden face).
  - In `window_row` / `glass_wall`, keep the glass ≥ 0.08 m from the wall plane (behind a frame reveal, or proud with
    the frame), or delete the massing face behind full curtain walls (`M_NorthAdd*`, `M_Podium_North` N).

### LOW

8. **SE clerestory south slope is all glass.**
   - `M_SouthEast_Clerestory` S slope (`MAT_AtriumGlass` with glazing bars), u 334.7–388.9, v −146.4…−142.33.
   - Google obliques (headings 350, 255) show mostly standing-seam metal, with a continuous glazed strip just below
     the ridge. The lidar dropout is only at v ≈ −142.5.
   - Make v −146.4…−144.0 `MAT_MetalRoof` with ribs, and keep `MAT_AtriumGlass` only for v −144.0…−142.33.
   - Moderate confidence.
9. **West-bar pyramid skylights became plant boxes.**
   - Google top-down shows square hipped glass skylights on the east half of the bar roof near the drum.
   - The `ROOF_MechUnits` clusters at G (299–301, −92…−90), (298–301, −112…−110) and (299–301, −117…−115)
     (tops 32.4–33.8) are those skylights.
   - Replace them with `MAT_SkylightGlass` pyramids like `ROOF_NorthAdd_Skylights` (about 3.5 m square, peak ≈ 32.8).
10. **Cast-stone surrounds on every generic window.**
    - Affected: all `FAC_*_R0/R1/R2/RU` rows.
    - The photos show plain punched openings with dark green-grey frames, pilaster strips and belt courses, and no
      architraves. Dropping the surrounds also saves triangles.
11. **NOTES / model mismatch on the south face.**
    - NOTES says nine tall windows on the SE south face at 5.4 m pitch.
    - `FAC_SouthEast_S_Tall_0` has ten (560 tris = 10 × 56; the `eye_south` render shows 10).
    - Recount from the tennis-court walk and fix one or the other.
12. **Duplicate same-material walls.**
    - `M_SouthEast_Clerestory` repeats the `M_SouthEast` E / W / S walls from 16.22 to 30.1 (1,445 m² coincident).
    - About 20 smaller same-material overlaps exist between adjoining podium blocks.
    - No visible flicker (same material), but there are doubled faces in the collider and shadow.
    - Start the clerestory solid at the SE roof (≈ 30.0).
13. **Small ground gaps.**
    - `FAC_EastRotunda_W` bottom at +0.31 above the DEM at G (380.2, −90.9), where it meets the gym east bay.
    - `FAC_ForbesEntrance_Doors` at +0.13–0.19.
    - Extend both to the DEM, or add a 0.2 m `MAT_Concrete` sill / step.
14. **Collider headroom.**
    - `COLLIDER_COHON_UC` is 7,734 / 8,000.
    - Everything added for defects 1, 2 (except walls), 5, 6, 8 and 9 should be `cm_collide = 0` or in
      `COHON_UC_DETAIL`.
    - Defect 3 changes the collider (piers + recessed wall); re-run `hero.mjs stats` after it.

## Not defects (checked)

- **`M_NorthTower` is the Forbes portal.** The 2016 photo shows a single tall pier at the west end and a cantilevered
  canopy slab at about pavilion-eave height, open below. The form and position are right; only the material is wrong
  (defect 2).
- **`SIGN_1`.** "Jared L. Cohon University Center" over the vestibule doors at 21.19–21.84 (F + 3.45…4.1) matches the
  lettered band in the 2016 photo. It is a 12-tri panel with `cm_collide = 0`.
- **The slot between `M_MidEast_S` and `M_SouthEast`** (v −114.8…−114.0, roof 27.84) is real: raw points have a median
  of 27.98. Verify's worst positive cell there is the parapet edge, not a modelling gap.
- **Pavilion west gables.** These match "University Center.JPG" and the 2015 photo:
  - the slot between two broad piers
  - the projecting multi-light bay on two slim columns over the entrance
  - the small pediment window and the dark raking eave
- **Loggia rhythm.** 19 bays at 6.12 m is consistent with the photos (one bay per three attic lights). It was not
  counted end to end; I found nothing that contradicts it.
- **Merson Courtyard.** These match the Google S oblique:
  - the buff two-storey wings with the green bay windows near the mouth
  - the concave bays either side of the portal
  - the glazed entrance strip and the drum's glazed axis strip
- **East rotunda.** A curved glazed drum over a column ring, with a flat roof and a round lantern on a cupola; this
  matches the Google E oblique.
- **Gym hip and monitor.** These match the Google obliques. The gym-top worst cells (36.4–36.7 against 34.94) are
  rooftop units just south of the monitor, which is acceptable.
- **Normals.** No closed component is inverted.
- **Budgets.** `hero.mjs stats` is ok:
  - triangles 24,510 / 60,000
  - glass naming ok (`MAT_AtriumGlass`, `MAT_Glass`, `MAT_GlassDark`, `MAT_GlassLight`, `MAT_SkylightGlass`)
  - SHADOW 856 / 3,000
  - COLLIDER 7,734 / 8,000

## Fixes after review (export pass, 2026-12-02)

All fixes are scripted and re-runnable: `src/massing.py` then `src/facades.py` (headless). `src/overlap_check.py` is a
new read-only depth-fighting check. It finds same-facing overlapping faces within 6 cm and prints them as exact
(< 5 mm) or near pairs.

High:
1. **Rotunda roof.** `M_Rotunda` is now a parapet ring: r 8.3–10.1, top 34.64, inner wall down to a well deck at
   33.0. `ROOF_Rotunda_Louvres` adds seven sawtooth strips along u at a 2.0 m pitch (ridges at v = cv −8 … +4). Each
   strip has a glazed steep face 33.0→34.3 facing −v (`MAT_SkylightGlass`) and a `MAT_MetalRoof` back slope 34.3→33.0
   over 1.9 m. The strips are clipped to the ring and have no collider. `ROOF_Rotunda_Fins` and the oculus cap are
   deleted. The first version left a 0.2 m gap at r 8.3–8.5 down to 32.5, which showed up as verify worst cells at
   r ≈ 8.4. The ring now starts at r 8.3, and none of the rotunda cells is among the worst cells any more.
2. **Forbes entrance.** New material `MAT_StonePanelGrey` (0.66, 0.64, 0.60) on the portal L-frame and soffit
   (`M_NorthTower`), on `M_Podium_NorthBand` and on `M_NorthAdd_WestParapet`. The west-facing face of `M_NorthAdd` is
   now grey stone with one recessed window: 6.0 × 4.6 m, sill 22.1, a 0.4 m stone reveal, `MAT_GlassDark` behind a
   3 × 2 `MAT_MullionDark` grid (`FAC_NorthAdd_W_Window`). At the NW Forbes end, `M_NorthAdd_Front` now starts at
   u 332.3, and the new `M_NorthAdd_FrontBox` (u 330.3–332.4, 22.45–27.83, `MAT_MetalPanelDark`) is the black box
   over the recess. It has a 2 × 2 grid of large lights on its west face, the Forbes curtain wall on its north face and
   two dark columns. The recessed west face below it has dark storefront glazing and a door. The Forbes north faces are
   unchanged.
3. **Cut loggia.** `M_WestBar` is now a notched prism. The upper slab and piers stand on u 289.4. The ground-storey back
   wall is at u 292.5, so the walk-through arcade is 3.1 m deep under a `MAT_CastStone` soffit at F + 7.6 = 25.18. The
   eave lip is at u 289.1 (lidar roof edge 289.0). There are 20 piers, each 1.4 m wide and 1.0 m deep, with no back
   face on the two end piers against the pavilions; the piers are collidable (`FAC_WestBar_W_Piers`). The doors, shop
   windows and second-floor windows are on the back wall. The attic windows, lintel band, pilaster strips, caps and
   plinths were kept. As predicted, verify IoU went down from 0.930 to 0.925. The waiver still holds: the lidar-only
   cells are the tree belts.

Medium:
4. **Rooftop units.** The DSM is now sampled on grid G at 1 m. A cell is dropped when a taller block or drum (roof
   more than 0.5 m higher) is within 1.5 m. That removed 233 cells: the ring around the drum, the AudEast walls, the SE
   north wall and the penthouses. Boxes are runs along u in grid G. The result is 103 boxes, down from 246.
5. **Gym S/W clerestory.** The same 3-light clerestory now runs on the S wall (6 windows, the `M_MechStack` stretch
   left out) and the W wall (10 windows). The sill is just above the podium roofs (`sill_tol` 0.12), and
   `cm_collide = 0`.
6. **Pavilion long faces** (`do_pavside`, north pavilion N and south pavilion S). Both pavilions are notched prisms
   with the ground storey 2.0 m back behind five full-depth piers and a cast-stone soffit at F + 5.0. The south
   arcade is open at its east end, and the west end is closed by the gable's corner pier. Each face has four bays
   between giant pilaster strips. Doors are in the middle bays and shop windows in the outer ones. The second storey
   has tall 3 × 4-light windows in dark frames, then a belt, a paired-window band under the eave, and a 0.75 m eave
   on brackets. The perpendicular pavilion walls get no plinth or windows across the open arcade.
7. **Depth fighting.**
   - `M_Podium_NorthBand` is inset 0.05 m and now starts at 27.85, on top of the north strip. `M_NorthAdd_WestParapet`
     and `M_NorthAdd_FrontBand` start at 27.75, and the parapet is pulled back to v 0.85.
   - Every glass surface now sits `GW` = 0.09 m in front of the wall it covers: the window modules, `glass_wall`,
     `door`, the loggia and arcade openings, the rotunda facets, the Merson portal and the east rotunda.
   - The generic Merson-portal window rows (`M_Podium_Portal` S) were drawn over the entrance strip, so they are gone.
   - Smaller fixes: the SE base stops under the sills; the pavilion-gable piers stop under the eave; the rotunda's
     small windows clear the stone band, and there are no bands across the axis glazing; the slot back-wall face
     coplanar with the massing is deleted; the gym east-bay band sits above the door frame; and the plinth on the
     arcade's open end now wraps the pier.
   - Result: `overlap_check.py` finds no exact pair between different materials over 0.1 m² (it was 50.7 m² for
     BuffBrick/MetalPanelDark, plus the glass pairs). It also finds no glass within 6 cm of an opaque wall. The
     remaining near pairs are the window bars 4 cm in front of their own glass and copings 5 cm over the roof.

Low:
8. **SE clerestory.** The south slope is bisected at v −144.0. Below that it is `MAT_MetalRoof` with standing-seam
   ribs; v −144.0 … −142.33 stays `MAT_AtriumGlass` with glazing bars.
9. **West-bar roof skylights.** There are now three hipped `MAT_SkylightGlass` pyramids (3.5 m square, peak 32.8) at
   G (300, −91), (299.5, −111) and (300, −116), and those cells are excluded from the plant boxes.
10. **Window surrounds.** The surrounds are dropped. Windows are plain punched openings: glass `GW` proud, a dark
    perimeter frame closing the gap to the wall, bars, and the cast-stone sill. Lintels were dropped too.
11. **SE south windows.** There are nine tall windows and nine slits (`n_max = 9`), as NOTES records from Street View.
12. **Duplicate clerestory walls.** `M_SouthEast_Clerestory` now starts at 30.0 on the SE roof.
13. **Ground gaps.** Every glazed door set has a concrete threshold down to F − 0.45. The east-rotunda facets have a
    concrete sill ring from F − 0.9 to F + 0.3.
14. **Collider.** New detail is in `cm_collide = 0` or `COHON_UC_DETAIL`. The collidable parts are only the loggia and
    arcade piers, the Forbes-box columns and the massing.

After the fixes:
- `hero.mjs verify --accept-iou` (trees): roof median 0.05 m, p95 0.37 m, bias −0.01, `iou_lidar_tolerant` 0.9253,
  `iou_osm` 0.946, 0 model-only cells beyond 1 m. The gate passes with the waiver; the only target missed is IoU,
  because of the trees.
- `hero.mjs stats`: 25,284 triangles, 260 objects, 17 materials, SHADOW 1,044 / 3,000, COLLIDER 11,947 / 16,000 (the
  kit's collider budget is now 16k, and the collider is not collapsed).
- Packed: 719.9 kB, 8 meshes, 16 primitives.

Renders (Workbench, under the render lock):
- the Cut loggia, eye level and inside the arcade
- the Forbes NW corner
- the rotunda from the air
- the gym from the SW
- the south-pavilion arcade and the north-pavilion Forbes face
- obliques from the NW and SE

They show the walk-through arcade, the sawtooth well, the S clerestory band, the stone portal and the west face, and
the SE glazed strip.
