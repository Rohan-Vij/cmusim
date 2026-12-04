# Residence on Fifth (4700 Fifth Ave): independent fidelity review

Reviewer pass 3, 2026-12-03 (resumed run; massing and facades were already built). I reviewed the model and changed
nothing. The .blend was never saved: the audit and the renders ran from scratch scripts outside the repo (Blender `-b`,
no `save_mainfile`). Both render batches and the Chrome session held a `render-lock.mjs` slot.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are grid G from NOTES.md (TH = 5.5°, +v = the
Fifth Ave front): `x = u cos TH − v sin TH`, `y = u sin TH + v cos TH`.
Model: `RESIDENCE_ON_FIFTH` in `blender/residence_on_fifth.blend` (34 mesh objects, 5,514 tris, 7 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify residence_on_fifth` and `hero.mjs stats residence_on_fifth`, re-run by me. Both give the same numbers as the facade pass.
- A world-space audit of all 34 objects (`renders/review/audit.txt`). It covers:
  - G-frame bounds, materials, `cm_collide`, `text`, zero-area and smooth faces (none), and material culling.
  - The lowest vertices of every grade-bearing object against the bilinear DEM.
  - The DEM along each face, for doors and plinths.
  - A coplanar scan within and between objects (BVH nearest ≤ 5 mm, |n·n'| > 0.999).
- Raw lidar points (`src/_pts.npy`) over the entrance canopy, as 0.5 m slices across u and along v.
- WORKBENCH renders in `renders/review/rv/`:
  - Top-down, and 8 obliques (headings 0–315°, 85 m out, 55 m up, target G (−88.3, 216.2), z 13).
  - The Street View spots: Fifth Ave (h175, h125), a close-up of the entrance, the S lane (h354, two pitches), the SE
    corner (h330, h264), S Neville St (h72), and the NE lot.
- Google Maps 3D (viewed only, nothing saved): top-down, an oblique from Fifth Ave (looking S), and an oblique from the
  E (looking W across the Central Catholic grounds).
- Google Street View (viewed only, nothing saved). Each was compared with the matching render:
  - Sep 2026 on Fifth Ave (pano `S8fJRa07…`, h175 with zooms on the upper storeys and the entrance).
  - Nov 2020 in the S lane (pano `iLHSWl-A…`, h354).
  - Mar 2025 on S Neville St (pano `09x59eHC…`, h72 with a zoom).
  - Nov 2020 at the SE corner (pano `a73U4sR1…`, h330).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.04 m, p95 0.20, bias 0.00, 0 model-only cells, model max 29.8 (vent stack; lidar points reach 29.9). The IoU gate is missed (`iou_lidar_tolerant` 0.8264). I checked the explanation and it holds: the lidar-only sample cells are N of the N face (Fifth Ave street trees, e.g. world (−96, 225) = G (−74.0, 233.2)), W of the oblique W face (the S Neville tree line), and S of the building (G (−71.4, 197.7)). No structure is missing. The export needs the `--accept-iou` waiver given in NOTES. Column positions were checked against the Fifth Ave pano: the pano's columns sit at the bearings predicted for u −102.2 / −95.9 / −89.7 / −83.35 / −76.1 to within about 2°, and so does the canopy. |
| Massing | 4 | Google 3D top-down and obliques match: the trapezoid slab with the oblique W face, four brick storeys on a cantilevered base, the brick penthouse with the NE cut-out pad, the 8-fan air handler S of it, small units W of it, the scattered roof vents and a light coping. The canopy's shape is wrong (defect 2), but that is a facade-level object. |
| N facade (Fifth Ave) | 3 | The base matches Street View: storefront over a low brick plinth, dark fascia, cream band, mezzanine ribbon, dark head under the brick soffit, and round light columns standing free in front of the 1.5 m recess. The columns stop under the top storey and the belt courses are right. Two things are wrong. The window layout of the **upper two storeys** is wrong on the whole face (defect 1). The entrance canopy is a half-round flat slab, but the real one is a barrel vault (defect 2). |
| S facade (lane) | 3 | The S lane pano matches the base layers (brick plinth to 5.6 with louvre grilles, bronze ribbon windows per bay, the tall white panel band, the cream ledge), the undercroft opening, and the column rhythm ending under the top storey. The upper two storeys have the same window-layout error as N (defect 1). Not modelled: the white band's vertical panel joints, a round exhaust hood and small wall lights (acceptable). |
| E / W end faces | 4 | The concrete grid (two square columns, exposed slab bands) is confirmed on W (S Neville pano) and on E (Google 3D from the E; the column positions s 8.0 / 16.1 from the S end match). The W recess under the cantilever, the cream mezzanine wall and the glazed S box match. Errors: the band under the top storey is brick, not concrete (defect 3). Row 1 on W lacks the single NW window beside the triple (defect 4). The E window layout is only seen at a glancing angle and is unconfirmed. |
| Roofs | 4 | Membrane, coping, penthouse with coping, door and louvre, air handler with 8 fan shrouds, 16 vents and 3 thin stacks. All match the Google 3D top-down. The thin dark lines on the penthouse roof in WORKBENCH renders are shadows of the vent stacks, not geometry. |
| Ground contact | 4 | Every grade-bearing skin reaches 0.32–0.46 m below the DEM and `M_MainBase` reaches 1.16 m below it. The round and square columns and the canopy posts are buried 0.4 m. The E service door is at grade. The main entrance doors stand 0.27–0.30 m above the Fifth Ave walk on the brick plinth (defect 5). |
| Model quality (web) | 5 | 5,514 / 60k tris, 7 materials (so one material is still free), glass naming ok (`MAT_GlassDark`, double-sided). Every opaque material is backface-culled. `SIGN_1` is a 12-tri flat panel with `text` "4700" and `cm_collide = 0`. The runtime's hero default style is light lettering, which suits the white numerals on the dark fascia. SHADOW 136 / 3,000, COLLIDER 4,106 / 16,000, `ok: true`. No zero-area or smooth faces. Coplanar contacts are only opposite-facing enclosed ones (penthouse / pad, penthouse / `M_UnitW1`, E door canopy / wall), plus two same-material slivers (defect 6). |

## Lidar metrics

`hero.mjs verify residence_on_fifth` (re-run 2026-12-03; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.20 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.00 m | |
| iou_lidar (raw) | 0.7529 | |
| iou_lidar_tolerant | 0.8264 | gate 0.95 ✘, target 0.97 ✘ (trees: see above and NOTES) |
| iou_osm | 0.9239 | |
| cells lidar-only > 1 m | 253 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 29.8 / 28.57 | (thin vent stack, raw points to 29.9) |

`gate_missed` is [iou_lidar_tolerant]. The export must pass `--accept-iou` with the reason in NOTES.md ("lidar-only
cells are trees …; 0 model-only cells, roof median 0.04 m"). I agree with that reason.

Entrance canopy, raw points (179 returns in u −89…−83.5, v 229.6…235, z 7.5…12):
- Across u (p50 per 0.5 m slice), z is 8.78 / 8.98 / 9.21 / 9.30 / 9.33 / 9.31 / 9.23 / 9.04 / 8.77 at u −88.5 … −84.5.
  That is an arched cross-section: springing at about 8.75 on both edges, crown 9.33 on u ≈ −86.3, a rise of 0.55 m.
- Along v, p50 stays 9.20–9.25 from the wall to v 233.5, and the full width (u −88.2 … −84.3) holds all the way to the
  front edge at v 234.1.
- So the plan is a rectangle. It is not rounded in plan.

## Prioritized defects

### HIGH

**1. N and S faces: the upper two brick storeys have the wrong window layout. Their pairs straddle the column lines;
they are not centred in the bays.**
- **Where:** `F_N_Upper`, `F_S_Upper` (holes), `D_N_Windows`, `D_S_Windows` (frames, sills). These are the storeys on
  FL[2] = 16.59 and FL[3] = 19.66, with windows at z 17.77–19.17 and 20.84–22.24. They are built in `facades.py`, in the
  upper-block loop, where `rows = [bay_windows([0.0] + cs + [F.L])] * 4` gives all four storeys the same layout.
- **Evidence:**
  - Fifth Ave pano (Sep 2026, h175, zoomed on the upper storeys). In storeys 1–2 the pairs are centred in the bays
    (for example the pair between columns −89.7 and −83.35), and the 7.25 m bay −83.35…−76.1 has two quarter-point
    singles, as modelled.
  - In storeys 3 and 4 every pair is centred **on** a column line: −102.2, −95.9, −89.7 and −83.35 are all visible.
    In storey 3 the column runs up between the two windows. In storey 4 the pair sits over the column's end. The gap
    between the two windows of a straddling pair is about 0.85 m, against about 0.3 m in a bay pair. Nothing is centred
    in the bays in those two storeys.
  - The S lane pano (Nov 2020, h354) shows the same switch between storeys 2 and 3, including a pair at −76.1. Google 3D
    from Fifth Ave shows it too: the top two rows sit over the column heads.
  - In the model's renders (`rv/sv_fifth_h175.png`, `rv/obl_h180.png`) all four rows are bay pairs, so the top half of
    the two long faces reads differently from the building.
- **Fix** (`facades.py`, upper-block loop, N and S branch):
  - Use `rows = [bay] * 2 + [straddle] * 2`, where `bay = bay_windows([0.0] + cs + [F.L])` as now.
  - Build `straddle` as `[c - 1.05, c + 1.05]` for each column s-position `c` in `cs` whose outer window edge clears the
    face ends by at least 0.5 m. That means centres c ± 1.05 with 1.25 m windows, a 0.85 m clear gap, and the 0.6 m
    column fitting between them.
  - This drops the corner columns: N −108.6 (s 41.69 from the NE corner, 1.14 m from the NW corner) and −67.6
    (s 0.69).
  - N gets pairs at the columns s 35.29, 28.99, 22.79, 16.44 and 9.19. S gets the same five column lines.
  - Optional: one extra single at about u −78.9 in the N face's 7.25 m bay, which the pano suggests in storey 4. The
    E-most 8.5 m bay (−76.1…−67.6) is hidden by trees in every view, so leave it blank above storey 2 unless a view
    confirms windows there.
  - The window count stays about the same (≈ 120). There is no tri-budget impact.

### MEDIUM

**2. The Fifth Ave entrance canopy is a barrel vault on a rectangular plan. The model has a flat slab with a half-round
front.**
- **Where:**
  - `F_N_Canopy` (`FACADE_N`): built by `facades.py` "Fifth Ave entrance canopy" (`outline` with a semicircle of r 1.8
    centred at v 232.32, dark sides 8.90–9.22, cap to 9.32).
  - Its two posts, at v 231.77–232.12 (about 2 m behind the front).
  - `SIGN_1` (u −86.83…−85.63, v 234.13–234.16, z 8.95–9.18), on the apex of the round front.
- **Evidence:**
  - The raw-point profile above: an arched cross-section with a 0.55 m rise, and the full 3.8 m width out to v 234.1.
    The half-round plan cuts about 1.4 m² off each front corner, where the lidar has returns.
  - Fifth Ave pano zoom: a straight, deep dark fascia band carrying the white "4700", with the light arched end of the
    vault rising above it.
  - Google 3D from Fifth Ave: a light, rounded-top canopy that is rectangular in plan, with posts under its front
    corners.
  - `rv/sv_fifth_entr.png` shows the model's flat dark disc.
- **Fix** (`facades.py` canopy block):
  - Replace the outline prism with a barrel shell over u −88.10…−84.30, from the recessed wall
    (v = N_V − RN + 0.15) to v 234.12.
  - Cross-section: a segmental arch from z 8.75 at both long edges to a crown of 9.33 at u −86.20 (8–10 segments), with
    `MAT_Concrete` on top, about 0.12 m thick.
  - Add a `MAT_MullionDark` fascia band 8.30–8.75 around the front and both sides, with a cream `MAT_Concrete` soffit
    at 8.30. The band's depth is read off the pano at about 0.45–0.65 m, so 8.30 is an estimate.
  - Close the front with a flat `MAT_Concrete` arched end panel (the lunette above the fascia).
  - Move the two 0.35 m posts to the front corners: u −88.10…−87.75 and −84.65…−84.30, v 233.62…233.97, from
    `z_walk − 0.4` to 8.30.
  - Re-seat `SIGN_1` as a flat panel centred on u −86.20, 0.02–0.04 m proud of the straight front fascia, 1.2 m × 0.40 m,
    z 8.33–8.73. Keep `text` "4700".
  - That is about +60 tris and no new material.

### LOW

**3. E and W end faces: the slab band under the top storey is brick, not exposed concrete.**
- **Where:** `F_E_Upper`, `F_W_Upper`, from `belt_courses(..., "concrete")`, which puts `MAT_Concrete` bands at Z_B and at
  all of `FL[1:]`, including FL[3] = 19.66 (19.51–19.81).
- **Evidence:** in the S Neville pano zoom, light concrete bands show at the soffit edge and at FL[1] and FL[2]. At
  FL[3] there is only a darker brick soldier course, and the square columns end at it. Google 3D from the E shows the same:
  no light band between storeys 3 and 4.
- **Fix:** in `belt_courses`, the concrete branch should loop `FL[1:3]` and then add a brick soldier course at FL[3]
  (`fbox(mb, F, s0, s1, 0.0, OFF + 0.04, FL[3], FL[3] + 0.24, BRICK, "FTD")`). This also removes the coplanar column-top /
  band-top sliver at z 19.81 (defect 6).

**4. W face, lowest brick storey: the single NW window is missing next to the triple unit.**
- **Where:** `F_W_Upper` / `D_W_Windows`, row 0 of the W branch:
  `[(3.0, 6.75, FL[0] + SILL, FL[0] + SILL + WIN_H)] + pair + [F.L - 2.0]`, with no single at s 2.0.
- **Evidence:** the S Neville pano (h72, zoomed) shows, in the lowest brick storey from the N, a single window under the
  storey-2…4 singles, then the 3-light unit, then the centred pair.
- **Fix:**
  - Add the single at s 2.0 to row 0.
  - Shift the triple to about s 3.4…7.15 (keep it 3.75 m wide), so that it clears the single by about 0.8 m and the
    s 10.3 column by more than 3 m.
  - Optional: a small dark louvre (0.45 × 0.9 m, `MAT_MullionDark`, `D_W_Windows`) just S of the centred pair in
    storey 3, as seen in the pano.

**5. The main entrance doors stand 0.28 m above the Fifth Ave walk.**
- **Where:**
  - `D_N_Doors`: u −87.3…−85.1, frame bottom at z 5.45.
  - `F_Nr_Base`: the brick plinth `fbox(..., zb, z_pl=5.45, BRICK)` runs unbroken under the doors.
  - The DEM at the doors is 5.15–5.19.
- **Evidence:** the audit (`GROUND D_N_Doors +0.28`). The Fifth Ave pano zoom shows the glass entrance doors under the
  canopy reaching the walk, with the brick plinth only under the fixed storefront either side.
- **Fix** (`recessed_base` / entrance-doors block):
  - Split the plinth at the door opening, s of u −87.3…−85.1.
  - Start the door glass, frame and centre mullion at `gz_uv(-86.2, 228.5)` ≈ 5.17, and keep the head at 7.60.
  - Add a 0.05 m `MAT_Concrete` threshold.

**6. Two same-material coplanar slivers. Neither is visible, but both are worth cleaning.**
- **Where:**
  - `F_W_Upper` (and `F_E_Upper`): the square column top at 19.81 is coplanar with the FL[3] concrete band top at 19.81
    (G (−107.53, 219.41)). Defect 3's fix removes it.
  - `D_N_Doors`: the door frame ring and the centre mullion are drawn in the same plane (`G_W + 0.05`) and overlap at the
    bottom and top rails.
- **Fix:** handle the first with defect 3. For the second, put the mullion at `G_W + 0.055`.

### Not defects / accepted

- The IoU gate miss is vegetation (see Lidar metrics). Use the `--accept-iou` waiver from NOTES.md at export.
- `hideProcedural` stays empty. The OSM neighbours in `ref.json` that come near the footprint are only Central Catholic
  (way/544174671, from world x −65 eastward; the model ends at x −86) and the Brother's House. Neither touches way/739910512.
- `SIGN_1` is a flat panel with the real wording "4700", drawn by the runtime in a real font. There is no faked lettering
  anywhere, and no building-name lettering was found in any view.
- The thin dark streaks on the penthouse roof in the WORKBENCH renders are the vent stacks' shadows (Blender only).
- Not modelled, all acceptable: the S band's panel joints, the round exhaust hood and the wall lights, the round
  concrete planter drum on S Neville St, and the drop-off curb and planting on Fifth Ave (those last two are landscaping).
- Unverified, kept as built:
  - The E face's window layout (only glancing views).
  - The storefront's brick plinth height along the S third of the W recess, where the DEM drops to 3.2 and leaves about
    2.2 m of brick under the glass. This is consistent with the pano but not resolvable in it.
  - The undercroft opening's height on S.
- For the integrate step, per the task notes:
  - Run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero residence_on_fifth --fix`, then
    `build_landscape.py`, then re-check.
  - The street trees on Fifth Ave stand about 1–4 m off the N face, and the S Neville tree line follows the W face.
  - Expect crown clashes with the round columns and the canopy.

## Fixes after review (export pass, 2026-12-03)

All six defects are fixed in `src/facades.py`, which is still re-runnable. The pre-fix script is `src/facades_prefix.py.bak`.
Check renders are in `renders/review/fix/` (n_face, entrance, w_face, s_face).

1. **High, upper-storey windows on N and S.** Storeys 1–2 keep the bay-centred pairs. Storeys 3–4 now have a pair
   straddling each column line (centres ±1.05 m, so the clear gap is 0.85 m and the round column runs up between the
   windows in storey 3). Corner columns −108.6 and −67.6 are left out by the 0.5 m end-margin rule. Storey 4 of N also
   gets a single at u −78.9, and the 8.5 m E bay stays blank above storey 2.
2. **Medium, canopy.** It is now a barrel vault over u −88.10..−84.30, from the recessed wall (N_V−RN+0.15) to
   v 234.12. A segmental arch runs from 8.75 to a crown of 9.33 at u −86.20 (MAT_Concrete). A straight MAT_MullionDark
   fascia 8.30–8.75 runs along the front and both sides, with a concrete soffit at 8.30 and a flat concrete arched end
   panel. The 0.35 m posts sit at the front corners (v 233.62–233.97, from z_walk−0.4 to 8.30). SIGN_1 has been
   re-seated as a flat 1.2 × 0.40 m panel on the front fascia (u −86.20, z 8.33–8.73), with text "4700" (12 tris, so
   the runtime draws it in a real font).
3. **Low, E/W bands.** Concrete slab bands are now only at Z_B, FL[1] and FL[2]. FL[3] gets a brick soldier course.
   This also removes the coplanar column-top/band-top overlap at 19.81.
4. **Low, W face.** I added a single window at s 2.0 in the lowest brick storey and moved the triple to s 3.4..7.15.
   I also added a small dark louvre (0.45 × 0.9 m) just S of the centred pair in storey 3.
5. **Low, entrance doors.** The plinth is split at the door opening. The door glass now runs down to a 0.05 m concrete
   threshold at gz_uv(−86.2, 228.5), and the frame and mullion run from there to the 7.60 head.
6. **Low, D_N_Doors.** The centre mullion is now at G_W+0.055, off the frame plane.

Box UVs (1 unit = 1 m) are re-applied to every mesh by the script.

**After the fixes:**
- **`hero.mjs verify`:** roof median 0.04, p95 0.20, iou_lidar_tolerant 0.826, iou_osm 0.922, 0 model-only cells.
  `ok` with the `--accept-iou` tree waiver from NOTES.md. `targets_missed` is IoU only.
- **`hero.mjs stats`:** 5,336 tris, 7 materials, SHADOW 136, COLLIDER 4,000, with no collapse.
- **Pack:** `public/models/residence_on_fifth.glb`, 174.1 kB, 7 meshes/primitives, 5,324 tris, `"ok": true`.
- **`hideProcedural`:** empty. No OSM way in `public/data/buildings.json` overlaps the footprint buffered by 1 m, and
  the nearest neighbour is The Brother's House, 14.8 m away.
