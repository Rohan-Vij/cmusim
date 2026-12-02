# Hall of the Arts: independent fidelity review

Reviewer pass 3, 2026-12-02 (resumed run; massing and facades were already built and verified). I reviewed the model
only and changed nothing. The .blend was never saved: every probe and render ran from scratch scripts outside the repo
(Blender `-b`, no `save_mainfile`). Every render and the Chrome session held a `render-lock.mjs` slot.
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers in (u, v) are the grid G from NOTES.md (TH = −15.04°):
`u = x cos TH + y sin TH`, `v = −x sin TH + y cos TH`.
Model: `HALL_OF_THE_ARTS` in `blender/hall_of_the_arts.blend` (90 mesh objects, 10,604 tris, 12 materials), built by
`src/massing.py` + `src/facades.py`.

Evidence used:
- `hero.mjs verify hall_of_the_arts` and `hero.mjs stats hall_of_the_arts`, re-run by me: identical to the facade pass.
- A world-space audit of every model object:
  - bottom vertices against the bilinear DEM
  - a coplanar same-facing contact scan (BVH nearest ≤ 5 mm, normals within 2.6°, area per object pair)
  - massing normals against each block's centroid (all outward)
  - zero-area and smooth-shaded faces (none)
- Blender WORKBENCH renders (REF hidden except terrain and neighbours):
  - top-down and 8 obliques (headings 0–315° every 45°, tilt 38°, 150 m, 35 mm, target G (358, −376) z 30)
  - eye-level views: Frew St front, Frew/SW addition junction, SW addition from the SW, Tech/Frew corner, tower east
    face, Tech St lobby, west wing from the Peace Garden, north wing from Kraus Campo, plus a court oblique and a roof
    oblique
  - 6 of these again with backface culling, which show no holes
- Google Maps 3D (viewed only, nothing saved): from the S (heading 0), the E (270), the N (180) and the W (90).
- Google Street View (viewed only, nothing saved):
  - Frew St at the bar (Nov 2024), heading 345
  - Frew St at the SW addition (Nov 2024), headings 35 and 40
  - Frew St east of the bar, toward the tower's south face (Nov 2024), heading 30
  - Tech/Frew corner (Jun 2013), heading 345
  - Tech St at the lobby (Nov 2024), heading 270
  - Peace Garden, west of the west wing (Jun 2013), heading 105

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.036 m, p95 0.12 m, bias −0.035, 0 model-only cells, model max 44.15 against DSM 44.28. The worst cells are edge spill of 0.4–0.7 m: north wing just north of its parapet, lobby NE corner, bar parapet. The IoU needs the waiver, and I endorse it (below). |
| Massing | 4 | Google 3D matches: the Frew St bar with the white roof box, the taller tan SE tower, the west wing, the SW addition with its raised brown roof, the low blue-faced north wing with the court strip, the open tree-filled court, and the Tech St lobby under a thin canopy. Misses: the bar roof's N–S curb (defect 8). The west strip is massed right but clad wrong (defect 1). |
| South facade (Frew St + SW addition) | 3 | The bar front is right: 3 rows of 3-light windows with a low transom (≈1.95 m wide on a 3.0 m pitch), continuous sill and head bands, and the railing at the base (Street View Nov 2024). The SW addition reads as a panel box on an undercroft, and the light silver Frew face colour (0.72) is right. Its west face (defect 2) and columns (defect 3) differ from 2024 Street View. |
| East facade (Tech St) | 4 | Tower east face: the window stack is at the north edge (louvre over a panel and 3 windows), and the sign `Carnegie Mellon University / HALL OF THE ARTS` is at the lower south part with the right wording and position. The 4 top louvres on the north and south faces are right. The lobby has the thin white canopy, the end pier, a single glass door pair by the tower and a curtain wall. Misses: the curtain wall position and the wall cladding (defect 6), the tower south-face slot windows (defect 5), and the stack sits about 1 m high (defect 7). |
| West facade | 2 | The west wing's brick face (7 bays × 3 rows) matches Street View 2013 and 3D. **But the west strip (G u 328.3–334.15, v −385.5…−379.7) is part of the grey metal-panel addition in reality, with a full-height glass slot where it meets the brick. The model clads it in cream brick with brick-style windows and sill courses** (defect 1). The SW addition's west face is too plain (defect 2). |
| North facade | 3 | The bright blue panel north face of the north wing (blank, no windows) matches 3D. The tower north louvres and the west wing's north end are right. Missing: the long white lettered band across the blue face (defect 4). |
| Courtyard | 3 | The open court with trees, the bar's north face with 3 window rows, the west wing's east face with windows and the one-storey court strip all match 3D from the N and E. Bay counts cannot be checked through the trees. The surface-mounted (not inset) windows are an acceptable trade-off. |
| Roofs | 4 | The membrane tray on the bar, the white mechanical box with louvres, the vents, the brown standing-seam centre on the SW addition, the tower coping, the north wing's raised south parapet and the skylight strip are all present and fitted to the lidar. Missing: the bar's N–S roof curb (defect 8). The SW addition's rim strips look rust-brown in 3D, not grey (defect 11, uncertain). |
| Ground contact | 5 | Every massing block and skin reaches below the DEM: bottom − DEM ≤ −0.28 m on all grade-bearing objects (`M_*`, `F_*_Skin`, `F_NorthWing_Cladding`, `F_LobbyLanding`). The lobby landing (24.80) is flush with the DEM (24.76–24.83). The undercroft columns stand on, and 0.05 m into, the paving slab. The lowest window sills are 1.6–2.0 m above grade on the Frew front and 0.6 m above the court floor. The basement louvre is +0.2–0.3 m above grade. No doors float or are buried. |
| Model quality (web) | 4 | 10,604 / 60k tris. Glass naming ok (`MAT_Glass`, `MAT_SkylightGlass`). `SIGN_1` is a 10-tri panel with `text`. SHADOW 264 / 3,000, COLLIDER 7,804 / 16,000 (lots of headroom). Every window, louvre, rail and joint object has `cm_collide = 0`. All faces are flat-shaded. Massing normals all point outward, and there are no holes with culling. Coplanar scan: one small different-material z-fight at the first Frew window (defect 9), and same-material overlaps between the bar edge wedges and the bar (defect 10). 12 materials is in line with the other heroes (8 meshes after pack). |

## Lidar metrics

`hero.mjs verify hall_of_the_arts` (re-run 2026-12-02; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.036 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.12 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.035 m | |
| iou_lidar (raw) | 0.7242 | |
| iou_lidar_tolerant | **0.8245** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.807 | |
| cells lidar-only > 1 m | 485 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max | 44.15 / 44.28 | |

**IoU waiver: I endorse it as written in NOTES.md.** I converted the 12 lidar-only samples in verify.json to G:
- (263, −442), (266, −442), (268, −441), (271, −445), (278, −447) are G u 368–385, v −357…−360, which is Posner Hall
  north and east of the party walls.
- (226, −473), (236, −476), (246, −480), (250, −479), (254, −481) are G v −398…−403, 2–7 m south of the Frew front,
  where the street-tree row stands (Street View Nov 2024 shows the large trees right at the railing).
- (219, −447) and (241, −450) are the Peace Garden shrubs west of the wing (G u 327.5, v −375) and the court trees.

This matches `src/lidar_only.py`: 0.981 once Posner and the trees are masked, with 0 model-only cells. Reason text for
export:
`--accept-iou "Posner Hall abuts the north/east sides inside the 6 m verify buffer, plus Frew St and courtyard trees; 0 model-only cells, residual median 0.04 m"`

## Prioritized defects

### HIGH

**1. The west strip is clad in cream brick with brick-style windows. In reality it is part of the grey metal-panel
addition.**
- **Where:**
  - `M_WestStrip`, G (328.3…334.15) × (−385.5…−379.7), roof 36.58, world NW corner (218.5, −451.9), SW corner
    (217.0, −457.5)
  - its skins and trim: `F_N_WS_Skin`, `F_N_WS_Trim`, `F_W_WS_Skin`, `F_W_WS_Trim`
  - its windows: `F_N_WS_R1_0`, `F_N_WS_R2_0`, `F_N_WS_R3_0`, `F_W_WS_R1_0`, `F_W_WS_R2_0`, `F_W_WS_R3_0`
- **Evidence:**
  - Street View Jun 2013 from the Peace Garden (camera ≈ G (313, −376), heading 105): the brick west-wing face (3
    rows of windows, about 7 bays) ends at a **full-height glazed slot**. South of the slot, a **grey metal-panel
    block projects toward the camera**, with horizontal panel joints and one punched window. By bearing, that block
    covers G v ≈ −380…−386, which is exactly the west strip.
  - Google 3D from the W: the tan brick ends at the same point, and the dark panel block with the glazed top band
    runs south from there to Frew St.
  - Street View Nov 2024 from Frew St (heading 35): the same west face, now in mid-grey panels with small punched
    windows, continues north from the SW addition well past the Frew front.
- **Fix** (`facades.py`, the "west strip" block and `set_wall_mat`):
  - Clad `M_WestStrip`'s north and west faces like the SW addition's west face: `MAT_MetalPanel` plus panel-joint
    reveals every 1.45 m (the same joint code as `F_SWA_PanelJoints`, which is `cm_collide = 0`).
  - Remove the brick sill courses and the cast-stone coping. Use a `MAT_MetalPanel` flashing at 36.58–36.70.
  - Put 2–3 small punched windows (≈1.2 × 0.9 m, dark frames) per row on the west face, on the same rows as defect 2.
  - Glaze the north face (v −379.7, 5.85 m wide) as a full-height slot: glass from about 24.0 to 36.3 with white
    mullions, or at least a 1.0 m slot at the west-wing corner (u 333.65–334.15) as in the 2013 frame, and panels on
    the rest.
  - Keep the massing rectangle unchanged, so the lidar fit is unchanged.

### MEDIUM

**2. The SW addition's west face is too plain.**
- **Where:**
  - the west face of `M_SWAddition` at u 328.3, v −402.15…−385.5, world (212.7, −473.6) → (217.0, −457.5), z 27.6–36.62
  - the single glazed strip in `F_SWA_Glazing` (v −401.55…−400.15)
  - `F_SWA_PanelJoints`
- **Evidence** (Street View Nov 2024 from Frew St at the SW, headings 35–40; Google 3D from the W):
  - mid-grey panels, slightly darker than the light silver Frew face
  - small punched windows (≈1.2 × 0.9 m, about 2–3 per row) in 2 rows on the lower half
  - along the top storey, a **recessed glazed clerestory band with vertical fins** (light green-grey in 3D), running
    the full length of the west face
  - a full-height glazed slot at the SW corner (already modelled)
- **Fix:**
  - Add 2 rows of punched windows on the west face (sills ≈ 29.2 and 31.6, about 3 m pitch), carried on over the west
    strip (defect 1).
  - Add a glazed band along the top storey (z ≈ 33.6–36.3, `MAT_Glass` set 0.15 m back, white fins every 1.2 m).
  - Optional: give the west face a slightly darker panel colour. Reusing `MAT_Louvre` or `MAT_RailSteel` would read
    as too dark; better is a new `MAT_MetalPanelGrey` ≈ (0.50, 0.51, 0.52). The pack already groups 13+ materials into
    8 meshes on other heroes.
  - Everything new is `cm_collide = 0` except the flush panels.

**3. The undercroft columns are the wrong section, colour and number.**
- **Where:** `F_SWA_Columns`: two round columns, r 0.15, `MAT_RailSteel` (near black), at G (328.75, −401.7) and
  (336.6, −401.7), world ≈ (213.2, −473.4) and (220.8, −475.4).
- **Evidence:** Street View Nov 2024 (Frew St, heading 35): the box stands on **square, light grey/white columns about
  0.4–0.5 m across**. There are three along the west side (front corner, middle and back) and one at the SE front
  corner.
- **Fix:**
  - Use square 0.45 m columns in `MAT_WhiteMetal` (or `MAT_Concrete`) at the two front corners, inset 0.45 m as now.
  - Add one or two more along the west side at about v −397 and −392 (the west face of the undercroft).
  - Keep them colliding. They are about 12 tris each.

**4. The north wing's white lettered band is missing.**
- **Where:** the north face of `F_NorthWing_Cladding`, v −349.75 (the cladding plane), u 341.85…367.3, world
  (239.4, −426.5) → (263.9, −433.1).
- **Evidence:** Google 3D from the N (heading 180): a long white band with a line of dark lettering runs across about
  80% of the blue face, at about 55–70% of its height. The lettering is illegible in 3D, and no Street View reaches
  that side. The face has no windows, which settles the NOTES uncertainty.
- **Fix:**
  - Add `SIGN_2`, a flat white box (≤ 48 tris, `MAT_WhiteMetal`, `cm_collide = 0`), about u 344.5–364.5,
    z 26.3–27.3, 0.03 m proud of the cladding.
  - Give it `text = "(lettered band on the north wing; wording not legible in the imagery)"`, so the runtime draws no
    text but the band shows.

### LOW

**5. The tower's south face has 4 small horizontal slot windows, not 2 square ones.**
- **Where:** `F_S_TW_Stair0_0` and `F_S_TW_Stair1_0` (0.8 × 0.9 m at u 376.65, sills 33.0 and 36.5), with the matching
  holes in `F_S_TW_Skin`. World ≈ (262.8, −478.5).
- **Evidence:** Street View Nov 2024 (Frew St east of the bar, heading 30): one vertical stack of **4 wide, short
  windows** (≈1.0 × 0.4 m), one per floor, at about 1/5 of the exposed face from the bar return (u ≈ 378), at roughly
  z 26.3, 29.8, 33.3 and 36.8. The 4 top louvres are right.
- **Fix:** Replace the 2 windows with 4 slots, 1.0 × 0.4 m, centred at u ≈ 378.0, sills ≈ 26.3, 29.8, 33.3, 36.8.

**6. The Tech St lobby glazing sits too far north, and the wall under the canopy is stone panels, not brick.**
- **Where:** `F_E_LOBBY_Detail` (curtain wall s 6.90–15.05, v −377.95…−369.8), the east faces of `M_EastWing2` and
  `M_EntrySkylight` at u 384.0, the end pier in `F_LobbyLanding` (0.6 m wide).
- **Evidence:** Street View Nov 2024 (Tech St, heading 270, nearly frontal):
  - door pair at about 7–15% of the face from the tower ✓
  - the curtain wall spans about 22–59% of the face (≈ v −380.4…−372.8), 6 bays × 3 rows (two transoms)
  - the northern ~40% is blank
  - the walls under the canopy are large beige stone panels with joints, not brick
  - the brick end pier at the Posner end is about 2 m wide
- **Fix:**
  - Move the curtain wall to s ≈ 4.5–12.1 and add a second transom (rows at ≈ 26.4 and 28.2).
  - Widen the pier to ≈ 2.0 m.
  - Give the u 384.0 faces `MAT_CastStone`, with joint lines every ≈ 1.5 m in `F_E_LOBBY_Detail`.

**7. The tower east stack may sit about 1 m too high.**
- **Where:** `F_E_TW_Stack_0/1/2` (25.5–28.2, 29.4–32.1, 33.3–35.9), `F_E_TW_StackLouvre` (37.7–39.5), world
  (273.7, −474.1).
- **Evidence:** Street View Nov 2024 (heading 270): the lowest window starts just above the brick plinth, roughly
  grade + 0.4. The louvre's bottom is about 2 m under the tower coping.
- **Fix:** If a closer frame confirms it, drop the stack by ≈ 0.8 m (windows 24.7–27.4, 28.6–31.3, 32.5–35.1, louvre
  36.9–38.7). The perspective from a low camera makes this estimate soft, so treat it as a check, not a must.

**8. The bar roof is missing its N–S curb.**
- **Where:** across the bar membrane at about u 352, v −378.5…−396.1, world ≈ (241, −456) → (237, −473).
- **Evidence:** Google 3D from the S and from the N both show a straight raised line (an expansion-joint curb) crossing
  the bar roof just east of the white mechanical box. The lidar does not resolve it (it is < 0.3 m).
- **Fix:** Add a 0.3 m wide, 0.2 m high `MAT_RoofMembrane` curb in `_ROOF_DETAIL` (`cm_collide = 0`), following the
  tray surface.

**9. The first Frew window column overruns the SW addition by 0.125 m.**
- **Where:** `F_S_BAR_R1_0`, `F_S_BAR_R2_0` and `F_S_BAR_R3_0`, first bay, centred at u 338.45, so the opening spans
  337.475–339.425. The wall `S_BAR` starts at `U_SB0` = 337.60. The west reveal of each first window is coplanar with
  the east face of `M_SWAddition` / `M_SWALobby` at u 337.6, world (224.0, −470.6), z 25.6–35.2: 0.27 m² per window,
  CreamBrick against MetalPanel/Glass.
- **Fix:** Start the bays at `338.70 + 3.02 k`, which keeps a 0.15 m brick jamb, or shrink the first window to 1.7 m.

**10. Same-material coplanar overlaps in the massing.**
- **Where:**
  - `M_SouthBarEdgeN`, `M_SouthBarEdgeS`, `M_SouthBarEdgeW`, `M_SouthBarEdgeE` against `M_SouthBar`: their outer side
    faces from 36.5 to 37.2 coincide with the bar's walls, 9–26 m² each, CreamBrick
  - `M_NorthWingParapet` against `M_NorthWing`'s south face, 16.5 m²
  - `M_SWAdditionRoof` against `M_SWAddition`'s north face, 4.3 m²
- **Evidence:** It is invisible today because both sides use the same material. It would shimmer if the brick ever gets
  a texture or UV-dependent shading, and it doubles collider triangles there.
- **Fix:** Start the edge wedges at 37.2 (the bar top) instead of 36.5, and drop the parapet's and the SWA roof's
  coplanar side faces.

**11. (Uncertain) The SW addition's roof rims and the west strip roof look rust-brown in 3D.**
- **Where:** the rims of `R_SWA_RoofSeams` (`MAT_MetalPanel`), and the `M_WestStrip` / `M_SWAddition` rim tops
  (`MAT_RoofMembrane`).
- **Fix:** Check one more 3D view. If confirmed, use `MAT_MetalRoofBrown` on the rims and the west strip top.

**12. (Optional) The lidar spill north of the north wing's parapet.**
- **Where:** cells (242…257, −441…−445), G v ≈ −363.3: model 29.58, DSM 29.9–30.25.
- **Fix:** The parapet (`M_NorthWingParapet`, v −364.4…−363.6) may be 0.3–0.5 m further north. Extending it to
  v −363.2 would only improve the residual. It is not required.

### Not defects (checked)

- `SIGN_1`'s wording, position (lower south part of the tower's east face) and size match Street View Nov 2024. I
  endorse the facade pass's request that the integrate step add the dark sans, left-aligned, no-background style to
  `data/signs.json`.
- The tower's window stack is at the north edge of its east face, as the facade pass corrected, not the south edge as
  in the massing notes.
- The dark faces in the WORKBENCH renders (the tower north face, the bar's east end above the lobby, the canopy
  soffit) come from studio lighting at grazing angles. The massing normals point outward, and the culled renders show
  no missing faces.
- The Posner party walls (u 367.3, v −364.4) have no windows, which is correct.
- 12 materials is within the norm (the other heroes have 8–28); the pack groups them into 8 meshes.

## Summary

The massing is excellent and placed to a few centimetres:
- The roof fit is median 0.04 m, and there are 0 model-only cells.
- The IoU shortfall is fully explained by Posner Hall and the trees.
- The Frew St bar front, the SE tower with its sign and window stack, and the Tech St lobby canopy all read correctly
  against 2024 Street View.

One high-priority facade error needs fixing before export. The west strip next to the SW addition is modelled as
cream brick with windows, but it is part of the 2008 grey metal-panel addition, with a glazed slot where it meets the
brick. The SW addition itself needs its west-face windows and clerestory band, square light columns, and the north
wing needs its white lettered band. The rest is low-priority polish. The collider has more than 8k tris of headroom.

## Fixes after review

All fixes are in `src/facades.py` (re-runnable: it re-runs `massing.py` in-process, then rebuilds every facade
collection). The massing tops are unchanged except the parapet extension in fix 12, so the lidar fit is the same.

| # | Severity | Fix |
|---|---|---|
| 1 | high | West strip is now part of the 2008 metal-panel addition. `M_WestStrip` walls are `MAT_MetalPanel`. `N_WS` is a grey panel skin with a full-height glazed slot (s 0–1.4 m at the west-wing corner, grade to 36.3, glass 0.15 m back, white transoms every 1.5 m). `W_WS` is a `MAT_MetalPanelGrey` skin with 2 x 2 punched 1.2 x 0.9 m windows on the SWA rows. Panel reveals every 1.45 m, broken round the openings. The brick sill courses and cast-stone coping are gone; a `MAT_MetalPanel` flashing runs at 36.58–36.70. |
| 2 | medium | SW addition west face: `M_SWAddition` is pushed in by D and a `W_SWA` skin in `MAT_MetalPanelGrey` (0.50, 0.51, 0.52) carries 2 rows x 5 punched windows (sills 29.2 / 31.6, 3.0 m pitch, one grid with the west strip), the corner glazing near the south end (soffit to 33.3), and a recessed clerestory band (33.6–36.3, 0.15 m back) with 14 white fins at about 1.2 m. The skin has an underside over the undercroft. The old surface glass strip and west panel joints are removed. |
| 3 | medium | Undercroft columns: 4 square 0.45 m `MAT_WhiteMetal` columns (both front corners, plus v −397 and −392 on the west side). They collide. The glazed lobby is set back to u 329.3, which leaves an open walkway along the west side with paving. The lobby west face got mullions and a transom. |
| 4 | medium | `SIGN_2`: a flat white `MAT_WhiteMetal` band (10 tris, `cm_collide = 0`) at u 344.5–364.5, z 26.3–27.3, 0.03 m proud of the blue cladding. Its `text` is a `(` note, so no lettering is drawn. |
| 5 | low | Tower south face: 4 slots of 1.0 x 0.4 m at u 378.0, sills 26.3 / 29.8 / 33.3 / 36.8, replacing the two 0.8 x 0.9 windows. |
| 6 | low | Tech St lobby: curtain wall moved to s 4.5–12.1 with transoms at 26.4 and 28.2 (6 bays x 3 rows). The door pair moves to s 2.55–4.35, the north end pier widens to 2.0 m, and the u 384.0 faces (`M_EastWing2`, `M_EntrySkylight`) are `MAT_CastStone` with joint lines on a ~1.5 m grid. |
| 7 | low | Not changed: the soft 0.8 m drop of the tower's east window stack needs a closer frame first. |
| 8 | low | `R_ExpansionCurb`: a 0.3 x 0.2 m `MAT_RoofMembrane` curb at u 352 across the bar roof, following the tray slopes (`ROOF_DETAIL`, no collide). |
| 9 | low | Frew bays start at 338.70 + 3.02 k, so the first opening starts 0.125 m east of the SWA and the coplanar reveal is gone. |
| 10 | low | The bar tray wedges now start at the bar top (37.20) instead of 36.5. `M_NorthWingParapet` starts at 29.55 (north wing roof 29.56 at its south edge), and `M_SWAdditionRoof` at 36.61 (rim 36.62). The remaining coplanar overlap is at most a 1 cm strip. |
| 11 | low | Not changed: the rust-brown roof rims are unconfirmed. |
| 12 | low | `M_NorthWingParapet` runs to v −363.2. The two worst cells north of it (245,−442) and (248,−443) left the worst-15 list; the medians are unchanged. |

Re-verified (`hero.mjs verify --accept-iou`): roof median 0.036 m, p95 0.12 m, tolerant IoU 0.8245 (the gate is
waived for Posner Hall and the trees, as in "Verify (massing)" in NOTES.md), 0 model-only cells, model max 44.15 against
DSM 44.28. The only missed target is the IoU, for the same reason.

Stats: 11,592 visual triangles, 13 materials (the new one is `MAT_MetalPanelGrey`), glass naming OK, signs `SIGN_1` and
`SIGN_2`. Shadow proxy 248 tris; collider 8,451 tris, with no collapse (kit budget 16k; the pass text's 8k predates
the kit raising it). All meshes have box-projected UVs (1 unit = 1 m). I checked the changes in 6 WORKBENCH renders
(west face, SW oblique, the north slot, the Tech St lobby, the north wing sign band, the tower's south face), all inside
the render lock.
