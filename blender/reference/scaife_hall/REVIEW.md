# Scaife Hall (2023): independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model only and changed nothing. The .blend was never saved. My probes and
renders ran from scratch scripts outside the repo, and every render and the Chrome session went through `render-lock.mjs`.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are the building grid G from NOTES.md
(TH = −15.8°). World (x, y) is given where it helps.
Model: `SCAIFE_HALL` in `blender/scaife_hall.blend` (54 mesh objects, 6,414 tris, 14 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me. The output is identical to the facade pass's numbers.
- World-space triangle scans of every model object:
  - coplanar faces facing the same way, from different objects, at ≤ 6 mm and at ≤ 4 cm
  - the signed offset of every facade face from the massing face behind it
  - glazing and door sills against the DEM, with grade = 8.10 on the plinth roof
  - SIGN_1 orientation and occlusion
  - signed volume of every massing solid
- Raw lidar (`src/_pts.npy`, p90 on a 1 m G grid) on the tower roof's worst cells.
- DEM/DSM sampled along every facade foot.
- Blender WORKBENCH renders:
  - top-down (ortho 90 m) and 8 obliques (headings 0–315° every 45°, tilt 35°, 130 m, 35 mm, target G (−50, −398), z 14)
  - 10 eye-level views: Frew St bar, Frew St tower, courtyard toward the tower E face, portal, plaza bar N, plaza tower N,
    hollow lane W, hollow NW, bar E end / yard, Frew St SE
  - 8 views with backface culling, which show no holes
  - 2 close-ups of the plaza-level doors
- Google Maps 3D (viewed only, nothing saved): top-down, plus obliques from the SSW, SW, W and N.
- Google Street View (viewed only, all Nov 2024):
  - 4829 Frew St, at headings 15, 20, 300 and 320 (the bar S face, the undercroft, the tower SE corner + sign, the tower E face)
  - 4807 Frew St at heading 350 (the tower S face, mostly behind trees)
  - 4809 Frew St at heading 300 (the bar E end, and the tower E face from the SE)

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof \|r\| median 0.06 m, p95 0.14 m, bias −0.05, 0 model-only cells, model max 31.3 against DSM 31.71. Tolerant IoU 0.9565 passes the gate but misses the 0.97 target (see below). The top `worst_cells` are a missing roof unit and a misplaced one (defects 6–8). |
| Massing | 4 | The three volumes match Google 3D: tower cube, lifted 2-storey bar, black-brick plinth with the plaza on top. Also right: the service yard, the penthouse and most roof units. The bar's S ground storey is modelled as a closed storefront next to a 6 m portal. In Street View it is a deep open undercroft (defect 2). |
| South facades (bar S, tower S) | 3 | Bar S: the bays, pilasters, two window rows with spandrels, thin overhanging roof slab and black-brick E ground storey all match Street View. Problems: the undercroft is wrong (defect 2), the glazed connector at the bar's W end is missing (defect 9), and the tower's folded panels are nearly flat with no floor ledges (defect 4). The sign is on the right face but oversized (defect 10). |
| East facades (tower E, bar E end) | 4 | From 4809 Frew St (SE) the tower E face matches: a solid SE zone with narrow windows, a 2-storey dark curtain wall framed by fins, a finned top storey, and recessed ground-storey glazing. The bar E end is solid panels over black brick, as modelled. The SE zone's folded panels are flat (defect 4). |
| North / west facades | 3 | Tower W: champagne fins and window columns over a ≈ 10 m dark base, matching the W oblique. Plinth W/N: brick with two window rows and a guard wall, plausible. Tower N: the GlassLight curtain wall (u −80.85…−65, 12.4–22.45) is unverified; in Google 3D from the N that face reads as champagne fins over windows (defect 5). Bar N: there is no current Street View, so I couldn't check the ground storey. The W-end door is buried (defect 1). |
| Roofs | 4 | The tower roof layout matches the top-down: large light penthouse centre-south, dark equipment cluster to its N, stacks at the W, units at the SE, light parapet ring. One unit is missing and one is 1 m off (defects 6, 7). Bar: flat green roof with a paver margin and light objects. The real objects are ~70 raised boxes in staggered rows on a browner field (defect 11). |
| Ground contact | 3 | Every massing block and skin reaches below the DEM. The plinth W/N and tower S bases sit 0.5–5 m below grade on the slope, as they should. **But three plaza-level doors are buried**: the bar's W-end door by 1.36 m, the tower E door by 0.39 m and the bar NW door at u −58 by 0.33 m (defect 1). |
| Model quality (web) | 4 | 6,414 / 60k tris, SHADOW 280 / 3,000, COLLIDER 4,776 / 16,000. Glass naming ok (`MAT_Glass`, `MAT_GlassLight`, `MAT_GlassDark`, `MAT_SpandrelGlass`). `SIGN_1` carries the real text and faces S (−v) clear of the skin. No holes with backface culling, massing solids all closed and outward. No same-facing different-material faces within 6 mm. But ≈ 1,450 m² of glazing sits only 3–5 cm in front of opaque massing faces, and roof louvres and pavers sit 2–5 cm off (defect 3). |

## Lidar metrics

`hero.mjs verify scaife_hall` (re-run 2026-12-02; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.06 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.14 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.05 m | |
| iou_lidar (raw) | 0.874 | |
| iou_lidar_tolerant | **0.9565** | ≥ 0.97 ✘ (gate 0.95 ✔) |
| iou_osm | 0.743 (OSM is the demolished 1962 building) | |
| cells lidar-only > 1 m | 81 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 31.3 / 31.71 | |

**Target miss: I accept the explanation.** The `lidar_only_sample_xy` cells are:
- W of the tower and plinth, on the wooded Junction Hollow slope: DSM 9–20 over DEM −1…−4.
- In the courtyard E of the tower: DSM 15–23 over DEM 8, which is the ornamental trees I saw in Street View.
- At world (−121…−119, −378…−374): Porter Hall's W wing inside the verify band.

None of these is building. The DSM along the bar's faces is 20–22.5, which is the bar itself and is already modelled.
No waiver is needed, because the gate passes.

## Prioritized defects

### HIGH

**1. Plaza-level doors are buried. The worst is the bar's W-end entrance: 1.36 m of it is below the plaza, so only a
1.0 m stub of door shows.**
- **Where:**
  - `F_BarGF_W_skin`: storefront glass and the `MAT_GlassDark` door at G u −64.1, v −386.9, world (−167.0, −354.8).
    Sill 6.74, door top 9.14. This face stands on the plinth roof (`M_Plinth_North` top = **8.10**), so the plaza cuts
    the door at 8.10 (render `door_barW`).
  - `F_BarGF_NW_skin`: the door at G (−58.0, −381.7), world (−159.7, −351.5), sill 7.77, also on the plinth (8.10).
    0.33 m buried.
  - `F_Tower_E_skin`: the door at G (−54.3, −400.8), world (−161.4, −370.9), sill 7.60, courtyard grade 7.99–8.08.
    0.39 m buried.
- **Cause:** the ground-storey bases were taken from the DEM (7.08–7.99 interpolated). Where the façade stands on the
  plinth, the true grade is the 8.10 plaza slab.
- **Fix** (`facades.py`):
  - For every ground-storey skin and door, take grade = 8.10 when the point is inside the plinth (u −78.3…−54.4,
    v −392.05…−363.0), else max(DEM, 8.0) in the courtyard.
  - Set the door sills to that grade:
    - bar W door 8.10 → 10.50
    - NW door at u −58: 8.10 → 10.50
    - tower E door: 8.05 → 10.45
  - Keep the storefront glass running 0.1–0.2 m below grade.
  - Re-render `door_barW` (eye G (−74, −387) z 9.7, looking E).

### MEDIUM

**2. The bar's S ground storey W of the portal is a flush storefront in the model. The real one is a deep open
undercroft with café seating that you can see through to the plaza.**
- **Where:**
  - `F_BarGF_SW_skin` (u −54.4…−43.5, v −396.77) and `M_Bar_Ground_W` (S face at v −396.65)
  - the 6 m portal at u −42.5…−36.5
  - around world (−151.5, −366.6)
- **Evidence:** Street View, 4829 Frew St, headings 15–20 (Nov 2024):
  - Under the bar there is a timber-and-glass lobby only at the W end, next to the tower.
  - From roughly u −50 to the start of the black-brick E ground storey (≈ u −36) the bar is open underneath.
  - In that open zone there are café tables and chairs, a white enclosed volume with one window set well back, and a
    view through to the plaza and Hamerschlag beyond.
  - The model shows a continuous storefront 1 m behind the bar face and a narrow dark tunnel (renders `sv_frew_bar`,
    `sv_portal`).
- **Fix:**
  - Keep `M_Bar_Ground_W` only for u −64…−50.
  - Make u −50…−36.5 an open covered passage: soffit at 12.4 in `MAT_AluminiumChampagne`, or `MAT_WoodCladding`
    where the lobby soffit is timber.
  - Add a small enclosed café volume, about u −47…−42, v −390…−385, 8.1–12.4, white panel (`MAT_MetalPanel`) with one
    window.
  - Move the S café storefront onto the lobby line at u −54.4…−50.
  - Confirm the passage's N side against the obliques. The portal and this terrace probably form one opening.
  - The lidar can't see under the bar, so the fit is unchanged. The collider follows automatically.

**3. About 1,450 m² of glazing sits only 3–5 cm in front of opaque massing faces. Windows will shimmer to champagne or
brick beyond about 220 m.**
- **Where** (signed offset in front of the massing face behind them):
  - 0.03 m: `F_Bar_N_bays` / `F_Bar_S_bays` / `F_Bar_W_bays` `MAT_Glass` (≈ 413 m²), `F_Tower_W_skin` `MAT_Glass`
    (152 m²), `F_Tower_S_skin` `MAT_Glass` / `MAT_GlassLight` (78 m²), `F_Plinth_W_skin` / `_N_skin` `MAT_Glass`
    (47 m²)
  - 0.04–0.05 m: `F_Tower_E_skin` `MAT_GlassLight` (365 m²), `F_Tower_N_skin` `MAT_GlassLight` (336 m²), `F_BarGF_*`
    `MAT_Glass` (180 m²)
  - Also 0.02 m: the `F_Roofs` `MAT_Louvre` band on the `M_RoofPenthouse` sides (96 m²). And 0.03/0.05 m: the roof
    pavers `MAT_Concrete` over `M_Bar_Upper`'s `MAT_GreenRoof` (105 m²).
- **Evidence:**
  - `src/main.ts` uses a standard-depth `PerspectiveCamera(70, …, 0.1, 4000)`, so the 24-bit depth step is
    ≈ d²/1.68·10⁶ m.
  - That step reaches 3 cm at ≈ 225 m and 5 cm at ≈ 290 m.
  - The LOD1 shell keeps the same geometry (`src/heroes/proxies.ts`).
  - Scaife is seen from Schenley Park / Flagstaff Hill and the Frew St approach at those distances. Margaret
    Morrison's review found the same 3 cm problem (its defect 5).
- **Fix** (pick one):
  - in `massing.py` / `facades.py`, inset the massing faces that are covered by a façade skin by ≥ 0.3 m above the
    ground storey (the shadow and the lidar fit barely change); or
  - push every glass plane to ≥ 0.25 m in front of the massing face. The reveal depth then comes from the skin.
  - For the roof: raise the pavers to real 0.15–0.3 m boxes (see defect 11), and set the louvre band ≥ 0.15 m off the
    penthouse.
  - Re-run the offset scan (all glass ≥ 0.2 m).

**4. The tower's folded panels are almost flat, and the floor ledges are missing.**
- **Where:**
  - the tower S face's E part, `F_Tower_S_skin` u −63…−54.4, around world (−170, −389)
  - the SE solid zone of the tower E face, `F_Tower_E_skin` v −420.25…−414.4
- **Evidence:** Street View, 4829 Frew St, headings 300/320:
  - Both corner faces are clad in angled (sawtooth) champagne panels, about 1.2–1.5 m wide. Each is folded so that
    one edge stands ~0.3–0.5 m proud, which reads as a fin.
  - A thin dark bronze ledge runs at every floor line (~12.4, 17.6, 22.0), and the same ledges cross the narrow
    E-face windows.
  - The model has alternate strips only 0.13 m proud and no ledges (render `sv_frew_tower`).
- **Fix:**
  - Rebuild these zones as triangular-prism panels: module 1.4 m, the proud edge 0.40 m out, `MAT_AluminiumChampagne`.
  - Add 0.15 m high, 0.25 m deep `MAT_DarkPanel` ledges at 12.4, 17.6 and 22.0 across both faces.
  - ~1.5k tris. Put the prisms in `_FIN_DETAIL`, or set `cm_collide = 0` on them.

**5. The tower's N curtain wall is unverified, and Google 3D reads that face as champagne fins over windows.**
- **Where:**
  - `F_Tower_N_skin` `MAT_GlassLight`, u −80.85…−65, z 12.4–22.45, world ≈ (−177.1, −357.7)
  - its shades in `F_Tower_N_detail`
- **Evidence:**
  - The NOTES source is the Architectural Record text ("curtain wall on the cube's north and east elevations") and
    one low-resolution oblique.
  - In the Google 3D oblique from the N (heading 180), the face W of the bar shows the same vertical champagne
    fin-and-window rhythm as the W face.
  - The model's render `sv_plaza_towerN` shows a large blue-grey glass wall.
  - The E curtain wall is confirmed by Street View; the N one is not.
- **Fix:**
  - Check a plaza-side photo (CMU news grand-opening gallery, KieranTimberlake project page).
  - If you can't confirm a full curtain wall, put champagne vertical fins (0.12 × 0.45 m, 1.4 m pitch, `_FIN_DETAIL`)
    over the GlassLight field, so the face reads like the finned top storey.

### LOW

**6. A rooftop unit is missing at G u −66…−63, v −402…−398.5, world ≈ (−171.0, −367.5).** These are the five worst
cells (model 26.45 against lidar 28.37–28.77). Raw points (p90, 1 m) there are 28.2–28.4, between `M_RoofMech_PH_N`
(29.4–29.6 in lidar ✔) and `M_RoofMech_E1` (28.4–28.5 ✔). Fix: add `M_RoofMech_C`, u −66…−63, v −402…−398.5,
26.45 → 28.3, `MAT_MetalPanel` / `MAT_RoofMembrane`.

**7. `M_RoofMech_SE2` is about 1 m too far north.**
- **Where:** model u −62…−57, v −413.5…−410, top 27.85. Its north edge gives the worst over-height cell, G (−60.7,
  −410.0), model 27.85 against lidar 26.54.
- **Evidence:** the lidar shows 27.5–28.0 over v −414…−411.
- **Fix:** move it to v −414.2…−410.8.

**8. The tower's E parapet is about 1 m too thin.**
- **Where:** `M_TowerParapet_E`, u −55.2…−54.4, top 27.7.
- **Evidence:**
  - The lidar reads 27.1–27.6 over u −56…−55 for the whole v −418…−408 run (cells G (−55.4…−57.4, −413…−415) are in
    `worst_cells`).
  - The E façade also projects to u −53.8.
- **Fix:** widen the E parapet / coping to u −56.2…−54.4 at 27.6, or add a 1 m flat `MAT_MetalPanel` ledge at 27.5
  inside it.

**9. The glazed connector at the bar's W end is missing on the S face.**
- **Where:** `F_Bar_S_bays`, first bay at u −54.4…−51.6, world ≈ (−159.3, −368.2).
- **Evidence:**
  - Street View (4829 Frew St, headings 15 and 320) shows a recessed, fully glazed bay between the tower E face and
    the first bar pilaster, over the full bar height 12.4–22.3.
  - It has dark mullions and a timber stair or wall visible inside.
  - Then about 11 regular bays follow. The model has 12 regular bays starting at the tower face.
- **Fix:** replace the first array element with a 2.6 m `MAT_Glass` storefront bay (mullions at 1.3 m, transom at
  17.6), recessed 0.4 m, and let the 11 bays start at u −51.8.

**10. `SIGN_1` is about twice the size of the real lettering.**
- **Where:** `SIGN_1`, 7.0 × 1.7 m, u −63.65…−56.65, z 9.6–11.3, world (−172.4, −388.3).
- **Evidence:**
  - In Street View the two-line "Carnegie Mellon University / SCAIFE HALL" block is about 4 m wide and 1 m tall.
  - It sits just above the black-brick base, starting ~1.5 m W of the SE corner.
  - `text.ts` fits the text to the panel width, so the letters will draw oversized.
- **Fix:**
  - Make the panel 4.2 × 1.1 m at u −60.2…−56.0, z 9.9–11.0, keeping the text.
  - The integrate step still needs the dark-letter style in `data/signs.json` (NOTES).

**11. The bar roof objects are flat 3 cm pavers in a regular 4 × 15 grid.**
- **Evidence:**
  - Google 3D shows ~70 raised light boxes (shadows visible) in staggered, slightly irregular rows.
  - They sit on a darker reddish-brown field.
- **Fix:**
  - Make each one a 1.0 × 1.4 × 0.3 m box.
  - Offset alternate rows by half a pitch.
  - Shift `MAT_GreenRoof` toward brown-grey (≈ 0.20, 0.18, 0.15 linear).
  - The 0.3 m height also removes the 3 cm paver overlap in defect 3.

**12. The champagne aluminium reads as dark bronze in oblique renders. NOTES call two new material names "reused".**
- **Where:** `MAT_AluminiumChampagne` (base 0.72/0.66/0.55, metallic 0.6, roughness 0.45).
- **Evidence:**
  - The real panels read as near-white, warm and matte in Street View.
  - With metallic 0.6 the tower renders dark brown in every WORKBENCH oblique (`obl000`–`obl315`). It will also go
    dark wherever the environment is dim.
  - `MAT_AluminiumChampagne` and `MAT_DarkBrick` are not used by any other hero, so NOTES' "reused" is inaccurate.
- **Fix:**
  - Set metallic ≤ 0.2, base ≈ (0.80, 0.76, 0.67) linear.
  - Correct the NOTES wording. Alternatively, reuse an existing name (e.g. `MAT_AluminiumPanel`) only if its colour
    matches.

## Not defects (checked)

- Ground contact of the massing and every skin base:
  - plinth W: bottom −3.54 / −3.87 against DEM −2.0…+3.1
  - tower W: −5.32 / −6.39 against −1.4…−3.9
  - tower S, which steps with the slope
  - bar ground: 5.92 / 6.92 against 7.1–8.8
  - service yard: 7.01 / 7.67 against 8.1–8.8

  Nothing floats.
- The lower window rows of the plinth W/N are 0.3–1.6 m under the DEM where the DEM rises around the NW stair
  (G u −78.3, v −373…−385; v −363, u −70…−76). That DEM is interpolated over the stair and the retaining edge. The
  lane is at −2.7 in the DSM, and the landscape pass owns that grade.
- Backface-culled views show no holes or flipped faces. All 22 massing solids have positive signed volume.
- No same-facing, different-material faces within 6 mm. Back-to-back massing contacts (tower/plinth,
  bar/ground-storey, roof units on the roof) are hidden internal faces.
- `F_Tower_N_skin` has nothing hidden inside the bar (u −65…−54.4).
- `SIGN_1`: 10 tris, front face normal −v (south), 4 cm proud, and no skin or detail face in front of it.
- Bar S/N bay rhythm (≈ 2.7 m), the two window rows with spandrels, the 0.9 m roof-slab overhang, the black-brick E
  ground storey with its door, and the solid bar E end over black brick all match Street View.
- The tower E face (solid SE zone, 2-storey curtain wall, finned top storey, recessed ground glazing) matches
  Street View from 4809 Frew St.
- The penthouse, N equipment cluster, W stacks and SE units match the top-down. Their lidar heights check out (29.2–30.8).
- The teal cooling towers at the plaza's NW stand on the plaza / Hamerschlag side, not on Scaife's massing. Leaving them
  out is fine.

## Fixes after review (export pass, 2026-12-02)

All fixes are scripted and re-runnable. `src/facades.py` re-runs `src/massing.py`, rebuilds the facades, roofs and
detail, adds box UVs (1 unit = 1 m) to every mesh, runs verify and saves. `src/offset_scan.py` is new: a read-only
depth-fighting scan that casts rays backwards from every face and reports any differently-coloured face that faces
the same way just behind it (within 0.20 m for glass, 0.06 m for other faces).

High:
1. **Buried doors.** The new `grade()` in facades.py is 8.10 on the plinth roof (u −78.3..−54.4, v −392.4..−363.0) and
   max(DEM, 8.0) everywhere else. Every ground-storey door sill now comes from it, and the glass runs 0.15 m below
   grade. The doors in the rebuilt model:
   - bar W end: G(−64.2, −386.9), sill 8.10
   - NW lobby: G(−58.0, −381.5), sill 8.10, and G(−53.0, −381.5), sill 8.00
   - tower E: G(−54.4, −400.8), sill 8.05
   - tower N: sill 8.10
   - new doors on the undercroft lobby: 8.03 and 8.09
   - bar NE: 8.00

   Every door is 2.4 m tall. The storefront glass is cut around each door, so no door sits on top of a glass plane.

Medium:
2. **Undercroft.** `M_Bar_Ground_W` now runs only from u −64 to −50 (`GF_W_E`), so u −50..−36.5 is one open
   undercroft with the portal under the 12.4 soffit. `M_Cafe` is a white `MAT_MetalPanel` box at u −47..−42,
   v −390..−385, from ground to 12.4, with one shopfront window toward Frew St. The lobby's S face (u −54.4..−50) has a
   timber strip and a café shopfront with a door. Its new E face (`F_BarGF_SE`), looking into the undercroft, has
   storefront glazing and a door. The NW lobby storefront is now u −64..−50. The lidar fit did not change.
3. **Glass too close to the wall.** The volumes that carry skins and glazing are now cores, set `INS` = 0.30 m behind the
   measured lines: `M_Tower`, `M_Bar_Upper` (S, N, W, E), and `M_Plinth_North` on its W and N faces. The facade
   skins, roof slabs, parapets and copings stay on the measured outline. Contact faces moved with the cores: the bar
   and `M_Bar_Ground_W` reach into the tower's inset, the plinth's S edge reaches T_N − 0.3, and `M_PlinthRail_W`
   runs to T_N − 0.3.
   - Closing the cavity: the bar soffit slab edges and roof slabs reach 0.32–0.37 m back and gained their back faces.
     Brick skin tops reach back to the core. The champagne skins got soffit faces where they step over the brick.
     Thin champagne flashings close the gap between the bar roof and the tower's fin storey.
   - The tower storefronts have jambs back to the core. The bar ground-storey storefronts stand 0.25 m proud of the
     brick, with jambs and a head band.
   - Curtain walls no longer have glass behind the spandrel band, and transoms are no longer buried inside the shades.
   - Roof: the penthouse louvre band is 0.18 m off the walls and closed on top. The bar roof margins are 0.15 m boxes,
     the tower walkway pads are 0.15 m, and the yard louvre door is a 0.15 m box.
   - `offset_scan.py` result: **0 m² of glass within 0.20 m of an opaque face**, down from about 1,450 m². The remaining
     27.8 m² of near pairs at ≤ 0.06 m are window bars and sill frames 3–6 cm in front of their own glass or reveal,
     ledges crossing the sawtooth panels, and one storefront mullion in front of the hidden ground-storey brick.
4. **Tower sawtooth panels and ledges.** `sawtooth()` adds triangular-prism panels (champagne, proud edge 0.40 m, from
   12.55 to 27.6) on the tower S face at u −65.6..−54.4 (8 modules of 1.4 m) and on the E face's SE zone (2 + 2 modules
   around the narrow window column). `ledges()` adds `MAT_DarkPanel` ledges, 0.15 m high and 0.25 m deep, at 12.4,
   17.6 and 22.0 across the whole S face and the E SE zone. All of these are in `SCAIFE_HALL_FIN_DETAIL` and don't collide.
5. **Tower N curtain wall.** The mullions are now champagne fins, 0.12 × 0.45 m at 1.4 m spacing, in `_FIN_DETAIL`,
   so the face reads like the finned top storey seen in Google 3D from the N. I found no plaza-side photo, so the
   glazing itself is still unconfirmed.

Low:
6. `M_RoofMech_C` added: u −66..−63, v −402..−398.5, top 28.30. The five worst roof cells (28.4–28.8) are gone. One
   remains: G(−65.8, −399.0) at 28.30 against 28.77.
7. `M_RoofMech_SE2` moved to v −414.2..−410.8. The over-height cell G(−60.7, −410.0) is gone.
8. The tower's E parapet: `M_TowerLedge_E`, a flat `MAT_MetalPanel` ledge at u −56.2..−55.2 at 27.50, inside the
   parapet. Two cells remain just outside it: G(−56.4, −414.0) at 26.45 against 27.16, and G(−57.4, −414.2) against 26.88.
9. Glazed connector: the first bar S bay is now a 2.6 m full-height `MAT_Glass` bay, 0.4 m behind the pilaster faces,
   with a mullion at 1.3 m and a transom at 17.6. The 11 regular bays start at u −51.8.
10. `SIGN_1` is now 4.2 × 1.1 m at u −60.2..−56.0, z 9.9–11.0, and 0.10 m thick. The integrate step still needs to add
    the dark-letter style to `data/signs.json` (see NOTES).
11. Bar roof: 70 raised light boxes (1.0 × 1.4 × 0.3 m) in 5 staggered rows on a browner `MAT_GreenRoof`
    (0.20, 0.18, 0.15).
12. `MAT_AluminiumChampagne` is now base (0.80, 0.76, 0.67), metallic 0.2, roughness 0.5. The NOTES wording is corrected.

Results after the fixes:
- `hero.mjs verify`: roof median 0.07 m, p95 0.26 m (the 0.3 m roof boxes on a flat 22.3 lidar roof), bias −0.04,
  tolerant IoU **0.9582** (was 0.9565, gate passes), iou_lidar 0.877, model-only cells 0, lidar-only cells 78.
  Only the 0.97 IoU target is missed, for the reasons accepted above. No waiver is needed.
- `hero.mjs stats`: 6,954 tris, 62 objects, 14 materials, glass naming ok. SHADOW 316 / 3,000. COLLIDER 5,343
  (≤ 8k, no collapse).
- `hero.mjs pack --glass-id`: `scaife_hall.glb` 241.9 kB, 8 meshes, 14 primitives, 6,944 tris, ok.
