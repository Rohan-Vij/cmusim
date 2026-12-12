# Rand Building: independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it: the .blend was never saved. Probes ran
in Blender `-b` with no `save_mainfile`:
- `renders/review/audit.py` writes `audit.txt` and `lidar_only.json`. It is adapted from the university_square review.
  It adds a collider built the way export builds it (`kit.proxies.build_all`, removed again afterwards), collider floor
  profiles along every approach, and knee/waist/head-height rays toward each door.
- `renders/review/multi.py` makes the WORKBENCH review renders.

The Chrome session and the renders held a `render-lock.mjs` slot (owner `rand_building`). I opened one tab and closed it
afterwards.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) use the NOTES.md frame (TH = 5.23°, +u toward S Craig
St, +v toward Fifth Ave). Model: `RAND_BUILDING` in `blender/rand_building.blend`. It has 100 mesh objects, 10,673 tris,
8 materials and `SIGN_1`…`SIGN_5`, and is built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run today. The numbers match NOTES.md. I re-ran verify with the NOTES waiver
  reason (W-gap grille structure + street trees), so `hero/verify.json` carries that reason again.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain):
  - overview: `top`, `obl000`…`obl315`, `roof`
  - eye level: `fifth`, `ne`, `porch`, `storefront`, `craig`, `henry`, `henry_se`, `lane`, `lane_e`, `garage`, `nw`,
    `nwdoor`, `wgap`
- Google Maps satellite and 3D, viewed only, nothing saved or traced: top-down, an oblique from the S, and an oblique from
  the NE over the Fifth/Craig corner.
- Google Street View, viewed only, nothing saved or traced:
  - Fifth Ave, Dec 2024, pano `AeWb0fZrZf6EIQ3RDOcRbA`, heading 165: the N face, storefront, Citizens letters and porch plinth.
  - Fifth Ave at Craig, Dec 2024, pano `hPuZZDM8-1X57wi9TdEjWQ`, headings 200 and 215 (pitch 40): the drum, the porch
    and the Fifth flight, and **"RAND" letters on the drum crown**.
  - S Craig St, Sep 2026, pano `sEQx-8DyojQyXHs4aPFWtA`, heading 300: the E face windows, the drum curtain wall, its
    fascia and the Craig flight.
  - Henry St, Nov 2024, pano `k_4HxBdPKciz_LMbGfjiJw`, headings 355, 354 (fov 20) and 318: the undercroft, the lane signs,
    the W bay and the garage ramp.
  - Henry St, Nov 2024, pano `bsnNcrM6up8RYOsW1ENk9g`, heading 10: the E dado bays, the SE corner and the pass-through to Craig.
  - Fifth Ave, Dec 2024, pano `Yi0cuHRA5r0iESjM194mNw`, heading 175: the NW glass corner, the door and the W-gap fence.

**Identity confirmed.** The plan matches the satellite and 3D views: the quarter-round NE drum, the set-back 6th floor
on N and E, the stepped NW and SE corners, the screen enclosure and machine room on the roof, and the undercroft on Henry
St. Google labels the building "RAND Corporation" and the drum carries "RAND" letters. The building is cmu:false.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.07 m, p95 0.14 m, bias +0.02, 0 model-only cells, `model_max_z` 39.58 vs DSM 40.26 (the screen unit). Every wall is on a lidar edge. Tolerant IoU 0.9247 misses the gate. The waiver holds: all 163 lidar-only cells are outside the outline (see below). |
| Massing | 4 | Footprint, drum, setbacks, stepped corners, penthouse and RTUs all match satellite and 3D. One error: the ground-storey soffit / storefront head is about 0.8 m too low (defect 2), so the ground storey reads squat and the band over it reads too heavy. |
| N (Fifth) and E (Craig) faces | 4 | 9 and 8 window columns in 3-column structural bays, deep-set two-light windows with a high transom, projecting sills, precast piers with granite feet, a storefront over frosted panels on a granite base, Citizens letters over the W bay, and a 6th-floor ribbon behind the ledge. All match the panos column for column. The soffit height is wrong (defect 2). |
| NE drum | 2 | Footprint and height are right and the porch is under it. Three things are wrong: the "RAND" letters on the crown are missing (defect 1), the glazing pattern differs (defect 4), and the porch fascia should be a light frosted band, not dark metal (defect 4). |
| S (Henry) face and undercroft | 3 | 13 columns × 5 rows, the open undercroft on piers, the dado-walled E bays, the pass-through to Craig and the lane signs on the fascia are all right. Wrong: the soffit is too low (defect 2), the W bay is closed by a wall with a dark portal where the real bay is open to the garage ramp (defect 5), the clearance text (defect 6), and the service door position (defect 9). |
| W face and NW glass corner | 4 | 11 × 5 punched windows on a granite course, the steel exit door, the full-height stepped glass corner and the glass doors at its foot are all right. Wrong: the doors stand on a 0.33 m granite curb (defect 3), and the curtain grid is coarser than the real one (defect 10). |
| Roofs | 4 | Membrane at 33.78 on the points, the S/W precast coping, metal coping on the set-back edges, the louvred screen enclosure with its unit, the machine room with door and louvre, the RTUs and the hatch all match the satellite. The vent clutter is plausible. |
| Ground contact | 5 | `audit.py` BURIED is empty. Skins run 0.3–0.85 m under the DEM. Every door sill is within 0.06 m of the grade or landing in front of it. |
| Entrances & walkability | 4 | The main lobby is under the drum: a porch at FFL 8.85, 4 risers of 0.167 from Fifth (sidewalk 8.29–8.31) and 7 from Craig (7.68–7.81). Collider profiles show a ≤ 0.17 m step everywhere. The bottom tread is 8.35 on grade 8.30. A head-height ray from the Fifth sidewalk runs free up to the lobby glass at r 6.5. Handrails don't collide. The NW door landing is 8.94 on grade 8.89–8.96. The lane, garage bay and service door are at grade with no collider underfoot, and a ray along the lane runs free through to Craig. Lost: the NW door curb (defect 3, visual only), and the straight flights with cheek walls (defect 7). |
| Model quality (web) | 4 | 10,673 / 60k tris. 8 shared-name materials: `MAT_GlassDark` (double-sided) and `MAT_GlassRail` are the glass. SHADOW 619 / 3,000, COLLIDER 7,841 / 16,000. Every massing volume is closed (0 non-manifold edges), there are no degenerate faces, and every detail object has `cm_collide = 0`. One z-fight in view, in the drum soffit (defect 8). The rest of the coplanar pairs share a material. |
| Signage | 2 | `SIGN_1`…`SIGN_5` are flat 10-tri panels with real `text`. That is right in principle, and "Citizens", "Pass-Through Lane" and "CLEARANCE 6'4"" are right. The most prominent lettering on the building, "RAND" on the drum, is missing (defect 1). `SIGN_4` has the wrong wording (defect 6), and `SIGN_2` is on the wrong side of the pier (defect 7). |

## Lidar metrics

`hero.mjs verify rand_building` (re-run 2026-12-11, unchanged from the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.07 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.14 m | ≤ 1.0 ✔ |
| roof_bias_median | +0.02 m | |
| iou_lidar (raw) | 0.880 | |
| iou_lidar_tolerant | **0.9247** | ≥ 0.95 gate ✘ (waiver), ≥ 0.97 target ✘ |
| iou_osm | 0.956 | |
| cells lidar-only > 1 m | 163 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 39.58 / 40.26 | |

**My classification of the 163 lidar-only cells** (`audit.py`, the same masks as verify): 94 multi-return (trees),
26 low < 4 m, 21 solid > 4 m, 19 DSM-only, 3 crown tops > 14 m. None is inside the outline.
- The solid / low cells at u −334.7…−331.0, v 178.9…218.3 are the 4–7.5 m structure in the W gap. Its height and
  interleaved returns match the NOTES "grille / trellis". It stands outside way/44150736.
- The cells along v 228.8…230.0 are the Fifth Ave trees and the bus stop, 2.6–3.8 m high.
- The cells at u −281.8…−277.8 are the S Craig St trees.
- The cells at (−287.5…−286.6, 180.9…183.0) are the Henry/Craig corner tree.
- The cells at (−289, 231–232) are a tree in front of the drum.

The waiver reason in NOTES stands as written.

## Prioritized defects

### HIGH

**1. The "RAND" letters on top of the drum are missing.** NOTES says no RAND lettering was found, but it is there.
- **Where:** the crown of the NE drum. Crown fascia `F_Drum*_skin` (METALD, `ROOF − 0.10` → `CROWN + LIFT` = 33.68 → 34.38),
  centre (−293.70, 217.69), r 10.0.
- **Evidence:**
  - Pano `hPuZZDM8…`, heading 215, pitch 40: four large raised silver/grey capital letters **"RAND"** stand on the
    drum's roof edge above the curtain wall. They face the Fifth/Craig corner.
  - The Google 3D oblique from the NE shows the same letters centred on the drum's crown. They span about half of the
    drum's projected width.
- **Fix:** in `facades.py`, append a sign to `SIGNS`, or build it directly as `SIGN_6`:
  1. A flat panel, `text = "RAND"`, about 6.0 × 1.2 m, centred on the drum bisector (angle 45°, plan point
     `arc(DRUM_R + 0.10, 45, 45, 1)` ≈ (−286.56, 224.76)). It stands upright on the crown, z 34.40 → 35.60, with its
     face normal pointing outward along 45° (plan direction (+0.707, +0.707)).
  2. A straight chord panel is fine: its 6 m chord sags only about 0.45 m from the arc. Put it in `SIGN_DETAIL` with
     `cm_collide = 0` and `MAT_MetalPanelDark` (a thin 0.05 m slab).
  3. Record it in NOTES.md (replace the "No RAND lettering" sentence).
  4. At integrate, add a `data/signs.json` style for raised brushed-metal letters with no board (`effect` raised, light grey
     text, `face` so it reads from both sides if wanted). That is a shared file, so it is not the export lane's job.
  5. Check that `hero.mjs verify` still passes: the letters raise `model_max_z` to 35.6 over a few drum cells. The DSM
     will show them only if the lidar caught them; expect at most 2–4 roof cells to move.

**2. The ground-storey soffit / storefront head is about 0.8 m too low on every face.**
- **Where:** `SOFFIT = 12.40` in `facades.py` drives several parts:
  - the top of `M_Base` and the base of `M_Lower`
  - the pier tops (`M_Pier_*`)
  - the storefront head and the band 12.40 → `BAND_TOP` 14.55 on N/E
  - the undercroft soffit and fascia on S
  - the drum fascia (`DRUM_Z0`) and the porch soffit
- **Evidence:** two faces give the same answer. In both I scaled from the 2.30 m floor-2 windows, which sit at
  14.80–17.10 and are lidar-anchored by the floor returns at 14.0 / 18.0.
  - Henry St, pano `k_4HxB…`, heading 355: the window is 95 px tall and the row pitch 165 px (= 4.0 m, so 41 px/m). The
    fascia between the floor-2 sills and the undercroft soffit is 65 px = **1.6 m**. The pier height, grade to soffit, is
    about 5.0–5.5 m above grade 8.0.
  - Fifth Ave, pano `AeWb0f…`, heading 165: the band between the storefront head and the floor-2 sills is **≈ 1.5 m**,
    on a window 83 px tall.
  - The model has 14.80 − 12.40 = 2.40 m.
  - Both readings put the real soffit / storefront head at **≈ 13.2–13.3**. That leaves a 0.7–0.8 m slab and beam zone
    under floor 2 at 14.0, which is more plausible than the modelled 1.6 m.
- **Fix:**
  1. Set `SOFFIT = 13.20` (keep `BAND_TOP` 14.55, so the band becomes 1.35 m) and re-run `facades.py`. The roof field
     and footprint do not change, so verify is unaffected.
  2. Check the dependants:
     - `SIGN_1` Citizens (`SOFFIT + 0.45`, 0.95 tall) would end at 14.60, above `BAND_TOP`. Use `SOFFIT + 0.20`, height 0.90.
     - The lane signs at `SOFFIT + 0.20` (13.40–13.62) still sit under the floor-2 sills.
     - The storefront transom `zfr + 2.45` and the porch lobby transom `FFL + 2.75` stay inside the taller glass.
     - The drum fascia moves to 13.20–13.80. The first drum rail at `(DRUM_Z0 + 0.60 + FLOORS[0]) / 2` then falls at
       13.90, almost on the 14.0 floor band: drop that rail.
  3. The porch, lobby and lane are then 4.3–5.4 m high, which matches the panos.

### MEDIUM

**3. The NW glass doors stand on a 0.33 m granite curb.**
- **Where:** `F_NW_b_skin` / `F_NW_b_detail`, u −324.25…−320.80, v 222.9, door centre u −322.52.
  - The granite base `F.mb.box(s0, s1, 0, F.off + 0.04, zb_, gm + 0.35)` runs the full face width to about 9.27–9.31.
  - The curtain glass starts there.
  - `glass_door(F, sc, 1.90, zs, 2.40, w=F.off)` starts at `zs` ≈ 8.96, so its bottom 0.33 m is drawn over solid granite.
  - Collider profile `nw_door`: a 9.27 spike at the door plane. Render: `nwdoor.png`.
- **Evidence:** pano `Yi0cuH…`, heading 175: the door bay's glazing comes down to a slim threshold at the landing.
- **Fix:** split the NW_B granite base and the curtain glass at `sc ± 0.95`. In the door span, take the glass down to
  `zs` and stop the granite at `zs − 0.02`. Keep the landing as it is. A collider ray will still stop at the glass, which
  is right: the door is closed.

**4. The drum curtain wall pattern and porch fascia do not match.**
- **Where:**
  - `F_Drum{0..13}_skin` / `_detail`: a 0.65 m `MAT_MetalPanelDark` band at every floor (`fz − 0.45 … fz + 0.20`) and
    vertical mullions every 1.12 m.
  - The porch fascia `DRUM_Z0 … DRUM_Z0 + 0.60` is `MAT_MetalPanelDark`, as is the crown fascia.
  - Renders: `ne.png`, `porch.png`, `obl225.png`.
- **Evidence:**
  - Pano `sEQx…`, heading 300, and pano `hPuZZ…`, heading 215: the drum reads as dense horizontal glazing, with a slim
    horizontal mullion about every 1.0–1.4 m (3 per storey), vertical joints at about 1.1 m and only a slim line at each
    floor.
  - The Google 3D view shows a light teal-grey band per storey.
  - The bottom of the drum over the porch is a **light frosted-glass fascia band**, the same look as the frosted rails,
    not a dark metal box.
- **Fix:**
  - In the drum loop, shrink the floor band to about 0.25 m (`fz − 0.15 … fz + 0.10`) and use a light spandrel glass for
    it (a new `MAT_SpandrelGlass`, light teal-grey, about (0.45, 0.55, 0.55)). The name follows the night-lighting
    convention.
  - Add two horizontal transoms per storey (`fz + 1.35`, `fz + 2.70`), each 0.06 m `MAT_MullionDark`, in `_detail`.
  - Make the porch fascia box `MAT_GlassRail`. Keep the crown fascia dark metal under the RAND letters.
  - If a new material would exceed 8 packed meshes, reuse `MAT_GlassRail` for the spandrel band instead.

**5. The W undercroft bay is a closed wall with a dark portal; the real one opens onto the garage ramp.**
- **Where:** `F_UC_back_skin`, v 189.0, portal u −323.20…−317.20 (`ga`/`gb`) under a concrete beam, plus `SIGN_5` at
  10.69–10.99. Render: `garage.png`.
- **Evidence:** pano `k_4HxB…`, headings 318 and 355.
  - In the W bay (u −324.8…−315.75) the back is a **low wall (≈ 1 m) with a steel railing**. Behind it the garage ramp
    drops away, lit by daylight from the W gap, with ivy and the SEI beyond.
  - The "CLEARANCE 6'4"" beam is set further back, over the ramp, near the W end.
  - Blue recycling bins stand in the bay against the low wall.
  - There is no full-height wall with a portal at the bay's back line.
- **Fix:**
  1. Replace the portal hole + MULL quad with a ~1.0 m precast dado and a steel rail (rail in `RAIL_DETAIL`, or
     colliding so players can't step onto the unmodelled ramp).
  2. Above the dado, either leave a dark recess about 3 m deep (a box void in the back wall with a dark soffit) or close
     it at v 189 with a near-black `MAT_MullionDark` panel set back 3 m.
  3. Move `SIGN_5` onto a beam at the recess's back opening, at about grade + 2.4.
  4. The walk surface stays at grade.
  5. This is less certain than defects 1–4: no pano looks straight into the bay. Have the export lane look once at pano
     `k_4HxB…` heading 318, zoomed, before building it.

**6. `SIGN_4` reads "Clearance 9'6"" but the real sign reads "Clearance 9' 8"".**
- **Where:** `SIGN_4` (the code builds the lane signs as `SIGN_3`/`SIGN_4`), u −311.23…−310.03, v 183.37, z 12.60–12.82.
- **Evidence:** pano `k_4HxB…`, heading 354, fov 20: both green signs are legible. They read "Pass-Through Lane ↓" and
  "Clearance 9' 8"".
- **Fix:**
  - Set `text = "Clearance 9' 8\""`. The arrow is optional, and only if the runtime font has U+2193.
  - Fix the sign list in NOTES.md, whose numbering is off: SIGN_3 is "Pass-Through Lane", SIGN_4 "Clearance 9' 8"" and
    SIGN_5 "CLEARANCE 6'4"".
  - Both lane signs want a green panel / white text style in `data/signs.json` at integrate.

**7. The porch: the "4570" plinth and straight flights with cheek walls.**
- **Where:**
  - `SIGN_2` "4570" is on the frosted base panel of the first N storefront bay, W of the porch pier: u −297.59…−297.04,
    z 8.90–9.12.
  - The flights are arc steps at angles 4–32° (Fifth) and 60–88° (Craig).
  - `rail_run` covers 0–3.5° and 88.5–90°.
- **Evidence:**
  - Pano `hPuZZ…`, heading 200, zoomed: E of the first N pier, under the drum, a **granite plinth wall about 2.4 m long
    topped by a frosted-glass rail** carries "4570". The Fifth flight starts E of that plinth.
  - Both flights (pano `hPuZZ…`; pano `sEQx…`, heading 300) are bounded by granite cheek walls with frosted panels and
    a handrail on top.
- **Fix:**
  - Extend the platform edge on the Fifth side with a 0.9 m granite plinth plus a frosted rail over angles 0–14°.
  - Start the Fifth flight at about 15°.
  - Add 0.25 m granite cheek walls (colliding) at each flight's two ends.
  - Move `SIGN_2` onto the plinth's frosted rail face, about 0.55 × 0.22 at FFL + 0.6, facing Fifth.
  - Keep every riser ≤ 0.17 and re-run the `ENTR main_fifth` / `main_craig` profiles: the flights must still reach the
    sidewalk.

**8. The drum soffit z-fights.**
- **Where:** in every `F_Drum{i}_skin` at z = `DRUM_Z0` (12.40):
  - the fascia box bottom face (`"FD"`, `MAT_MetalPanelDark`, w 0…0.16)
  - `rect_z(..., 0.0, F.off, DRUM_Z0, -1, PRE)` (w 0…0.10)
  - Both lie in the same plane and face down. `audit.txt` COPLANAR: `M_Lower` / `F_Drum*_skin` MetalPanelDark and
    PrecastLight pairs at 12.4.
- **Failure:** looking up from the porch, the soffit edge flickers between dark metal and cream.
- **Fix:** drop the `rect_z` (the fascia's D face already closes it), or remove `"D"` from the fascia box. Re-run
  `audit.py`: the `F_Drum*` / 12.4 pairs must be gone.

### LOW

**9. The steel service door is in the lane bay; the dark door in the pano is in the W bay.** In pano `k_4HxB…`, heading
318, the dark (lift/steel) door is at the back of the W bay, immediately W of the pier at u −315.75, at about u −317.
The model has it E of that pier, at `sd = S_BAYS[1] + 1.4` (u −314.35), in the lane bay. Fix:
- Move it to u ≈ −317.0. If defect 5 opens the W bay's back, put it in the 1.5 m wall stub next to the pier.
- Update `SERVICE_DOOR` and NOTES.

**10. The NW curtain grid is coarser than the real one.** Pano `Yi0cuH…`, heading 175: the NW glass has horizontal
transoms about every 0.7–0.8 m and vertical mullions about every 1.2 m. The model has a 1.5 m vertical pitch, a floor
spandrel and one sill rail. Fix:
- In `curtain()`, pitch 1.2 m.
- Add two more 0.05 m transoms per storey (`fz + 1.8`, `fz + 2.9`).
- That is about 300 tris.

**11. Coplanar same-material pairs.** Every window sill box top (`F_*_detail`, `MAT_PrecastLight`, top at `za`) lies in
the reveal floor's plane (`build_regions` → `rect_z(a, b, G_W, w, za, 1, rm)` with `rm = PRE`). There are 65 + 55 + 36
+ 32 + … hits at 14.8 etc. The material and the world-box UVs are the same, so it does not flicker today. Optionally skip
the reveal floor on holes that get a sill (as in university_square), which also saves about 600 tris.

**12. Frosted base panels.** On N and E, the real frosted panels are **free-standing glass guard panels on posts** in
front of the storefront glass, on the granite curb (pano `AeWb0f…`). The model has a solid frosted box up to
FFL + 0.55. This only matters at eye level. Optionally make the frosted box 0.03 m thick, at w `OFF_G − 0.10`, with
`MAT_MullionDark` posts every 1.55 m.

**13. Unverified, left as they are:**
- Whether Citizens has its own street door. None is visible in pano `AeWb0f…` or `Yi0cuH…`, so access is probably
  through the lobby.
- Where the lane bay's floor goes. The pano suggests it slopes down toward its back wall.
- Doors on the W face other than the exit door. The gap is fenced from Fifth.

**14. Site items (landscape / integration, not this hero):**
- The blue bins and yellow bollards on Henry St.
- The black fence closing the W gap at Fifth.
- The W-gap grille structure (the lidar-only cells).
- Street trees on Craig (v 197 / 205.5 / 214 / 223) and Fifth, and the Henry/Craig corner tree. All have trunks outside
  the model, so keep them in `tree_hero_clash.py`.
- The tree in front of the drum at about (−289, 231.5), 8 m: check that its crown does not run into the drum glass.
  Shrink `r` if it does.

## Notes for the export lane

- Fix order:
  1. Defect 1: `SIGN_6` "RAND".
  2. Defect 2: `SOFFIT` 13.20 and its dependants.
  3. Defect 8: the drum soffit z-fight. It is a one-line change; do it together with defect 4.
  4. Defect 4: drum bands, transoms and fascia.
  5. Defect 3: the NW door curb.
  6. Defect 6: the sign text and NOTES sign numbering.
  7. Defect 5: the W bay, after one look at the pano.
  8. Defect 7: the porch plinth and flights.
  9. Optionally defects 9–12.
- Re-run `src/facades.py` (`massing.py` is not needed: the `SOFFIT` change is inside `facades.py`). Then:
  1. `hero.mjs verify --accept-iou "<NOTES waiver reason>"`: the roof field must stay unchanged except for the RAND
     letter cells.
  2. `stats`, `export`, `pack`.
  3. `manifest`, with `--name "Rand Building"`. Keep cmu:false. No `--hide` is needed: OSM has no separate way for the
     drum or penthouse.
- Budgets are relaxed: 10.7k tris, collider 7.8k / 16k. The drum transoms and curtain-grid detail belong in
  `WINDOW_DETAIL` with `cm_collide = 0`. The porch cheek walls, plinth and W-bay dado should collide.
- Re-run `renders/review/audit.py`:
  - BURIED must stay empty.
  - The `F_Drum*` 12.4 COPLANAR pairs must be gone.
  - The `ENTR main_fifth`, `main_craig` and `nw_door` profiles must have no step > 0.17 m between the sidewalk and the
    door. The `nw_door` spike at the door plane must be gone.
  - `HRAY main_fifth` at 1.6 m must still reach the lobby glass.
- Manifest viewpoints:
  - Main entrance: the eye on the Fifth/Craig corner sidewalk at about (u −281, v 231), looking SW at heading 225 in the
    plan frame (`porch.png` is that view).
  - The drum with RAND: from the Fifth/Craig intersection, about (u −272, v 238), looking SW (`ne.png`).
- Lettering: the runtime draws real font glyphs on `SIGN_` panels. Never model the RAND letters as boxes or strokes.

## Fixes after review (export pass, 2026-12-11)

All fixes are in `src/facades.py` (re-runnable; backup of the reviewed script in `src/facades_preexport.py.bak`).
The .blend was rebuilt with `facades.py` and saved; `massing.py` was not re-run.

| # | Defect | Fix |
|---|---|---|
| 1 | "RAND" letters missing (high) | `SIGN_6` text "RAND": a 5.6 x 1.2 m, 0.05 m MAT_MetalPanelDark panel standing on the crown band at z 34.40-35.60, tangent at r 9.75 on the 45 deg bisector, normal (+0.707, +0.707) in plan (world normal (0.64, 0.77)). In SIGN_DETAIL, `cm_collide = 0`. NOTES updated. |
| 2 | Soffit 0.8 m low (high) | `SOFFIT = 13.20` (BAND_TOP stays 14.55): M_Base / M_Lower split, piers, storefront heads, undercroft and porch soffits, drum fascia all follow. `SIGN_1` moved to SOFFIT+0.20, 0.90 high (13.40-14.30). The drum mid rail was dropped. Roof field unchanged. |
| 3 | NW doors on a 0.33 m curb | NW_B granite base split at the doors (s ± 0.95); in the door span the granite stops at zs-0.02 and the glass runs down to zs (8.94); curtain verticals skip the door span below the door head. Audit `nw_door` profile: the 9.27 spike is gone (8.94 flat from the door plane to the landing edge). |
| 4 | Drum glazing / porch fascia | Floor bands are now slim light lines fz-0.15..fz+0.10 in MAT_GlassRail (no 9th material), with 0.06 m MAT_MullionDark transoms at fz+1.35 and fz+2.70; the porch fascia is MAT_GlassRail; the crown fascia stays dark. |
| 5 | W undercroft bay (less certain) | The 6 m portal is replaced by a 5.6 m opening (u -323.8..-318.2): a 1.0 m precast dado (collides) with a concrete cap and a steel rail (6 posts, top + mid rail), a near-black ramp void above it to grade+3.6, and a set-back concrete clearance beam at grade+2.40..2.75 carrying `SIGN_5` "CLEARANCE 6'4"". The ramp itself is not modelled. |
| 6 | Sign wording / numbering | `SIGN_4` text "Clearance 9' 8\"". NOTES numbering fixed: SIGN_3 Pass-Through Lane, SIGN_4 Clearance 9' 8", SIGN_5 CLEARANCE 6'4", SIGN_6 RAND. |
| 7 | Porch layout | A granite plinth (r 9.7..10.3, 0..13.6 deg, top = Fifth sidewalk + 0.9 = 9.26) with a frosted rail to FFL+1.05; the Fifth flight now spans 15-32 deg; 0.25 m granite cheek walls (sloped top, collide) with frosted rails at both ends of both flights; one centre handrail per flight. `SIGN_2` "4570" is on the plinth rail at FFL+0.60, facing Fifth. Risers unchanged (Fifth 4 x 0.167, Craig 7 x 0.167). |
| 8 | Drum soffit z-fight | The precast `rect_z` under the drum fascia was removed; the fascia box bottom is the only face. Audit: no `F_Drum*_skin` self pairs at the soffit. The remaining M_Lower / F_Drum*_skin "COPLANAR" lines are bounding-box false positives (the faces abut along r = 10 and do not overlap). |
| 9 | Service door in the wrong bay | Moved to u -317.0 at the back of the W bay, just W of the pier (`SERVICE_DOOR` uv (-317.00, 188.0), z 8.05). |
| 10 | NW grid coarse | `curtain()` pitch 1.2 m and 0.05 m transoms at fz+1.8 / fz+2.9. |
| 11 | Sill / reveal floor overlap | Punched windows and the 6th-floor ribbon have no reveal floor any more; the sill box runs back to the glass plane. |
| 12 | Frosted base panels solid | Not changed (optional; it would open the storefront base course in the collider). |

Checks after the fixes:
- `hero.mjs verify --accept-iou "<NOTES reason>"`: roof median 0.07, p95 0.14, bias +0.02, iou_lidar_tolerant 0.9247 (waived: the
  W-gap grille structure + street trees), cells_model_only_beyond_1m 0. The gate is ok, and the only target missed is IoU, which the waiver covers.
- `hero.mjs stats`: 11,309 tris, 8 materials, glass naming ok, 6 signs, SHADOW 619 / 3,000, COLLIDER 8,443 / 16,000 (not collapsed).
- `renders/review/audit.py` re-run into `renders/review/audit_after_fix.txt`: no BURIED, no DEGEN, all massing closed;
  `ENTR main_fifth` / `main_craig` max riser 0.17 from sidewalk to porch; `fifth_edge4` now meets the plinth (intended);
  `HRAY main_fifth` 1.6 m still reaches the lobby glass; the lane rays run free through to Craig; 163 lidar-only cells, all outside.
- Renders (Workbench, under the render lock): `renders/fixes/{ne,porch,storefront,garage,nwdoor,henry,obl225}.png`.
- Export + pack (`--glass-id`): `public/models/rand_building.glb`, 352.7 kB, 8 meshes / 8 primitives, 11,249 tris, pack ok.
- Manifest `data/heroes/rand_building.json`: cmu false, no hideProcedural (no other OSM way overlaps the footprint),
  3 viewpoints, sources.

For integrate (shared files this lane does not edit): add `data/signs.json` styles for rand_building: SIGN_6 raised metal
letters (background none, effect raised), SIGN_3 / SIGN_4 green panels with white text, and SIGN_1 green lettering.
