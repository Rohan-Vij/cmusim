# College of Fine Arts: independent fidelity review

Reviewer pass 3, 2026-12-02. I reviewed the model only and changed nothing. The .blend was never saved; every render
and probe ran from scratch scripts outside the repo. The only repo files I wrote are this one and the re-run
`hero/verify.json` / `hero/stats.json` (identical numbers to the facade pass).
Frame: X = east, Y = north, Z = NAVD88 − 272 m. Grid frame G as in NOTES (TH = −15.04°; u ESE from the Mall front to
Kraus Campo, v NNE from the Hunt side to the lot). Model: `CFA` in `blender/cfa.blend` (73 objects, 14,753 tris,
13 materials), built by `src/massing.py` + `src/facades.py`.

Evidence used:
- `node scripts/hero.mjs verify cfa --accept-iou "<the NOTES reason>"` and `stats cfa`, both re-run by me.
- Read-only Blender probes on the **evaluated** meshes:
  - signed volume and non-manifold edges of every massing solid;
  - coplanar overlapping triangles between objects or materials (z-fighting), with true polygon-overlap area and a
    visibility test (overlap centre not inside a closed massing solid);
  - glass buried in massing: every glass triangle tested 5 cm along both sides of its normal for being inside a closed
    massing solid;
  - object z range against the DEM under it (doors, steps, base rows).
- Blender WORKBENCH renders, under the render lock: top-down (ortho), 8 obliques (heading 0–315°, 32°, 230 m, 35 mm),
  an aerial over the central roof, and street cameras at eye = DEM + 1.6: the Oct 2015 Mall pano position (164.1, −368.5)
  at 18 / 55 / 130 mm, the north lot (231.0, −315.0), the south garden (205.1, −442.3), Kraus Campo, a niche close-up,
  the entrance, both pavilion fronts and three corners.
- Street View (viewed only, never saved), Chrome inside a render-lock burst:
  - **Oct 2015** Mall pano at (164.1, −368.5): h 105 wide, h 95 / 80 / 72 zoomed on the arcade, frieze and north end;
  - **Jun 2013** at the north end of the arcade, G ≈ (283, −295), h 165: looking south along the arcade face;
  - **Jul 2015** pano inside the north (Gothic) niche;
  - **Jun 2013** Fine Arts lot, h 195: head-on north elevation.
- Google Maps satellite top-down (viewed only). The 3D oblique view would not frame the building (camera jumped off
  campus twice), so massing was judged from the top-down, the lidar and the panoramas.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roofs are lidar-exact: median \|r\| 0.072, p95 0.31, 0 model-only cells, `iou_osm` 0.954. Re-profiling the raw points along the Mall front shows one continuous central cornice edge at u 290.8–291.0 for all of v −330…−292, so the single-plane arcade is right. I endorse the IoU waiver (below). |
| Massing | 4 | Matches the satellite top-down: hollow rectangle, hipped ring with raised decks, low flat central block with the octagonal lantern and two ridged skylights, pale attic band along the front. The largest verify misses (≤ 1.0 m) are small offsets of `M_RoofUnitS`, the lantern skirt and `M_SouthDeckVent` (worst_cells), all inside the targets. |
| West (Mall) facade | 3 | Right: five deep round-arched niches at the right pitch and crown, the entrance in the middle one at terrace level, brick archivolts, the frieze with a tablet over each arch, modillioned cornice, the pavilion fronts (granite base, diamond-bond blind panels, small carved-surround windows, pilasters, two tall stacked windows, heavy cornice). Wrong: (a) all four side niches repeat the Gothic program, but in Street View every niche is different; (b) the curved stone base bulges 0.42 m **out** onto the terrace, where the real one is a low concave bench inside the apse; (c) the arcade top is a blank 1.8 m stone slab where the real one is a moulded cornice under an ornamented band; (d) the frieze tablets are blank, but they carry the names of the arts. |
| North facade | 4 | Head-on Jun 2013 pano matches: 6 bays, granite base storey with green 3-light windows, the glazed door in the 2nd bay from the west, tall 3-light first floor, mezzanine pairs, ornamented belt, two-storey stacked units with a spandrel, modillioned cornice. Missing: the carved head panel over each upper unit and the two downpipes (low). |
| South facade | 4 | Same grid, ground 3 m higher so the base storey is buried, door up a five-riser stair in the 4th bay from the west (as NOTES' Jun 2013 pano). I did not re-check it in imagery. |
| East (Kraus Campo) facade | 3 | Plausible 12-bay version of the end grid, but there is no outdoor panorama, so the bay rhythm and row structure are **assumed**, not confirmed. |
| Courtyard faces (above the central roof) | 2 | Seen from the Mall and the aerial render: the north pavilion's courtyard face has **1 window** and the south pavilion's has **2**; the real faces show 3 columns of tall windows each (Oct 2015 h 72). The back range's courtyard face shows tall stacked units with a plain frieze; the real visible top storey is a row of squat attic windows over an ornamented band, under a dentilled cornice (Oct 2015 h 80). |
| Roofs | 4 | Pale grey-green standing seam with ribs, decks, ridge cap, the studio skylight band on the east slope, the glazed lantern with glazing bars and the two ridged skylights all read right against the satellite view. |
| Ground contact | 4 | Entrance doors at the terrace (22.95; DEM 22.9–23.0). North door sill 20.13 on a step block over DEM 20.0–20.2. South stair from DEM 22.3 to the 23.3 sill. The base-storey windows ride the north slope. Nothing floats. The one bad contact is the bulging niche base (defect 2), which also blocks the walk. |
| Model quality (web) | 4 | 14,753 / 60k tris, 13 shared material names, glass naming ok, SHADOW 415 / 3,000, COLLIDER 10,182 / 16,000. No glass is buried in massing (0 of 524 glass tris hidden on both sides). No visible different-material z-fighting. Massing solids have positive volume. No `SIGN_*` panels although the tablets carry legible names (defect 4). Minor hygiene items in defect 9. |

## Lidar metrics

`hero.mjs verify cfa --accept-iou "<NOTES reason>"` (re-run 2026-12-02; identical to the facade pass):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.072 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.31 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.06 m | |
| iou_lidar_tolerant | **0.9357** | ≥ 0.97 ✘ (gate 0.95 ✘): **needs the waiver** |
| iou_osm | 0.9537 | |
| cells lidar-only > 1 m | 233 | |
| cells model-only > 1 m | **0** | 0 ✔ |
| model_max_z / dsm_max_in_footprint | 49.40 / 49.47 | |

`stats`: ok (triangles 14,753; glass naming ok; signs ok (none); SHADOW 415; COLLIDER 10,182).

**IoU waiver: I endorse it.** The lidar-only sample cells lie outside the walls: (186–192, −410…−397) and (202–205,
−353…−347) are the Mall trees in front of the pavilions (both stand in the Oct 2015 pano), (233, −417) is the Hunt/Posner
planting, and (248–251, −367…−359) is Kraus Campo planting. `cells_model_only_beyond_1m` = 0 and the raw-point profile of
the central front shows no missed structure. Re-run verify with the same `--accept-iou` text after the fixes.

## Prioritized defects

### HIGH

**1. All four side niches repeat one Gothic program; the real five niches are all different.**
- **Where:** `FAC_Arcade_Niches` and `FAC_Arcade_Detail` (the colonnettes, canopy band and three figures built in the
  `for k, c in enumerate(ARCS)` loop of `src/facades.py`). Niche centres at the wall (u 291.45), north to south:
  N1 (204.10, −363.57), N2 (202.35, −370.08), N3 entrance (200.60, −376.60), N4 (198.84, −383.12), N5 (197.09, −389.64).
- **Evidence (Oct 2015 Mall pano h 95 / h 80; Jun 2013 at the north end, h 165):**
  - **N1** (north): Gothic. Clustered colonnettes, gabled canopies with pinnacles, standing figures, a ribbed half dome. This is the one modelled.
  - **N2**: classical. A columned aedicule (two columns each side carrying an entablature) round a central niche,
    with a **fluted shell / coffered half dome**.
  - **N3** (entrance): **coffered** half dome, a column each side of the doorway, dark glazed doors.
  - **N4**: a dense carved screen of figures and arcading filling the apse, deeper relief than N1.
  - **N5**: a flatter screen of rectangular carved panels with figures.
  - Every niche has the same low concave bench at its foot (defect 2).
- **Fix:**
  - Give `ARCS` a per-niche program instead of the single Gothic branch:
    - N1: keep the current Gothic set.
    - N2: an aedicule. Four `hexprism` columns (r 0.18, n 8) on 0.4 m plinths at ±1.1 / ±1.5 m from the niche axis,
      w −0.5…−0.9, up to about ZS − 0.6. Add an entablature box across them and a blank inner niche panel.
      Model the half dome as a shell: radial ribs every 15°.
    - N3: coffering on the half dome (2 rings × 8 ribs, `MAT_CastStone` boxes 0.08 m proud) and one column (r 0.2)
      each side of the door at ±1.25.
    - N4: a single carved screen. A `MAT_StoneCarved` slab following the apse 0.15 m in from the back wall, bench
      top to about ZS, with 3 × 2 shallow arched panels.
    - N5: the same slab with 2 × 3 rectangular panels.
  - Keep each extra under about 400 tris and `cm_collide = 0` (in `FAC_Arcade_Detail`).
  - Check with the `sv_wide` camera (Oct 2015 pano position, h 103, 55 mm): five visibly different niches.

**2. The niche base bulges 0.42 m out of the wall onto the terrace; the real base is a low concave bench inside the apse.**
- **Where:** `FAC_Arcade_Niches` (collidable), the `nm_.prism(q, T_TERR - 0.3, FB, ...)` call with
  `q = [(c + (ARC_R - 0.05) cos t, 0.42 sin t)]`. Here `w` is positive, i.e. outward, so a 4.9 m × 0.42 m × 1.45 m stone
  block stands proud of the wall at each of N1, N2, N4, N5. It reads as a grey block in `sv_niche` / `sv_wide` and is
  a collider the player walks into.
- **Evidence:**
  - Jul 2015 pano inside N1: the bench's moulded lip curves **away** from the viewer (concave), following the apse, and the
    terrace's brick paving runs into the niche in front of it.
  - Oct 2015 / Jun 2013: the benches stay inside the openings. People sit on them at about knee height, so the seat is
    about 0.45–0.5 m. Above the seat is a plain stone dado to roughly 1.5 m, and the carving starts above that.
- **Fix:**
  - Replace `q` by a concave band inside the apse: outer edge on the apse curve at `NICHE_D - 0.05`, inner edge
    0.55 m in from it, i.e. `w = -(NICHE_D - 0.6) sin t`.
  - Seat top at T_TERR + 0.48 with a 0.06 m lip.
  - Raise the decoration floor `zf` for the side niches from `FB` (24.1) to T_TERR + 1.5 (≈ 24.45) and fill the dado
    behind the bench with `MAT_CastStone`.
  - The arcade wall's `rect_w(a, c, T_TERR, FB, ...)` infill then has to open the full arch width down to the terrace
    for all five niches, not only the entrance.
  - Re-run the collider walk: the terrace in front of the arcade must be clear up to u 291.45.

### MEDIUM

**3. The pavilion courtyard faces lose most of their windows (north 1 of 3, south 2 of 3).**
- **Where:** the `FACES` rows `("M_NorthPavilion", "S", [ROW_45], …)` and `("M_SouthPavilion", "N", [ROW_45], …)`.
  The north face is at v −292.3, u 292.8–314 (mid (216.77, −360.91)); the south face is at v −331.0 (mid
  (206.73, −398.29)). Built: `FAC_NorthPavilion_S_R0_2` (1 unit, west-to-east bay 3 only) and
  `FAC_SouthPavilion_N_R0_0` (an array of 2).
- **Cause:** the `ok` test needs `max(lo) <= sill - 0.3` (34.3) over the window span ± 0.35 m. `cover()` samples 0.3 m
  out from the wall, so:
  - `M_CentralAttic` (35.15, u 292.9–296.1) kills the west bay on both faces;
  - `M_SkylightN` (ridge 34.63), which runs right up to v −292.3, kills the middle bay on the north face.
- **Evidence:** Oct 2015 h 72. The north pavilion's courtyard face shows three columns of tall two-storey windows
  between the front and the back range, with the attic and the skylight below their sills.
- **Fix:** for the courtyard faces, keep the window and raise its sill locally, `sill = max(34.6, max(lo) + 0.4)`, the way
  `w3g` rides the slope. Take the height off the top if needed (`H = sill0 + H0 - sill`, minimum 5.5 m). Alternatively,
  exclude the attic and skylights from `cover()` for these faces. Expect 3 bays on each face. Check with the `roof` aerial
  and `sv_tele`.

**4. Back range courtyard face: wrong top storey.**
- **Where:** `FAC_BackRange_W_R0_0` (9 × `tall2n`, 34.6–41.8) and `FAC_BackRange_W_Bands` (plain frieze 42.5–43.1 +
  cornice band). Wall at u 314.0, mid (222.37, −382.46).
- **Evidence:** Oct 2015 h 80 / h 95. Above the central block's cornice, the visible top of this face (z ≈ 36.5–44 from
  the Mall) shows:
  - an **ornamented band** (anthemion/fret relief, like the arcade frieze) at about 39.5–40.5;
  - a row of **squat attic windows** (about 1.4 m tall, one per bay, each a 2–3 light) directly under the cornice;
  - a **dentilled / modillioned cornice**.

  The model instead shows the upper half of a tall stacked unit with a carved spandrel, and a plain band.
- **Fix:** for `("M_BackRange", "W")`, use rows `[(34.6, 4.4, "tall2n"), (41.0, 1.4, "pair")]`. Add a `MAT_TerraCottaBand`
  ornamented band 39.5–40.5 (the same profile as `BELT`) and modillions under the 44.0 eave (the `inset` branch of
  `bands()`, not the flat 43.0–44.0 cornice box). Keep 9 bays. Check `sv_tele` against the pano.

**5. The central cornice/parapet is a blank 1.8 m stone slab.**
- **Where:** `M_CentralFrontStrip` and `M_CentralParapet` (rebuilt from Z_CB_SOFF 32.9 to 34.05 / 34.68, front face at
  u 290.85, v −331.0…−292.3, centre (200.02, −376.45)) and the modillion row in `FAC_Arcade_Detail`.
- **Evidence:** Oct 2015 h 80: over the frieze tablets there is a moulded cornice with dentils, about 0.7 m deep. Above it
  sits a lower ornamented attic band, slightly set back. In `sv_wide` / `sv_tele` the model reads as one flat 1.8 m fascia
  over tiny modillions.
- **Fix:** keep the lidar envelope (top 34.68 at u 290.85–291.8), but split the face:
  - cornice corona 32.9–33.55 at u 290.85;
  - a 0.1 m cymatium;
  - the blocking course 33.65–34.68 set back to u 291.15, with a `MAT_TerraCottaBand` relief strip 0.6 m high on it.

  Model it in `FAC_Arcade_Detail` (not collidable), or by giving the parapet solid a stepped front. Verify must not change
  (the top surface stays).

**6. No `SIGN_*`: the frieze tablets carry the names of the arts.**
- **Where:** the five `MAT_StoneCarved` tablets over the arches in `FAC_Arcade_Detail`
  (`dm.box(c - 1.8, c + 1.8, 0.1, 0.18, Z_FR[0] + 0.1, Z_FR[1] - 0.1, ...)`, z 31.15–32.2).
- **Evidence:** Oct 2015 h 80 / h 95, legible: **PAINTING** over N1, **SCULPTURE** over N2, **ARCHITECTURE** over N3
  (the entrance). N4's tablet starts with M (probably MUSIC) and N5's is unread (probably DRAMA). The letters are cut in
  Roman capitals with V for U ("SCVLPTVRE", "ARCHITECTVRE").
- **Fix:**
  - Emit each tablet as its own box object `SIGN_1` … `SIGN_5` (≤ 48 tris, `cm_collide = 0`, `MAT_StoneCarved`), with
    `text` = the confirmed word: SIGN_1 "PAINTING", SIGN_2 "SCVLPTVRE", SIGN_3 "ARCHITECTVRE".
  - Give N4 and N5 a text only after a photo confirms the wording; until then make them `(` notes, e.g. "(MUSIC?)".
  - Style them in `data/signs.json` as incised dark text, at the integrate step.
  - Add the wording's source photos to the manifest `sources`.

### LOW

**7. Entrance details.** `FAC_Arcade_Detail` entrance doors are opaque `MAT_DarkBronze` with a small glass transom. The real
doors (Oct 2015) are dark-framed **glazed** double doors under a tall transom. Make the door leaves `MAT_Glass` panels in
`MAT_DarkBronze` frames (0.12 m stiles), and add the two flanking columns from defect 1 (N3). Centre (200.60, −376.60), sill 22.95.

**8. North / south upper units lack their carved head panels; no downpipes.** In the Jun 2013 lot pano, every stacked
upper unit (`FAC_NorthPavilion_N_R3_0`, and the same `tall2` units on S/E) has a carved panel over its head, about 0.6 m,
reaching up into the frieze zone. Two downpipes run full height on the north face, at about 1/6 and 2/3 of its width. Add
a `MAT_StoneCarved` head box to the `tall2` module (+1 box), and optional 0.12 m `MAT_RailSteel` downpipes
(`cm_collide = 0`).

**9. Hygiene (not visible, cheap to clean):**
- Same-material coplanar duplicates where massing solids overlap:
  - `M_BackRange` / `M_NorthPavilion` and `M_BackRange` / `M_SouthPavilion`: east walls at u 330.7 (165 / 159 m²),
    cap fascias at 331.6, and the body tops at 43.1 inside the caps.
  - `M_NorthDeck` / `M_SouthDeck` tops, coplanar with the pavilion hip tops at 48.35 / 48.30 (66 / 70 m²).
  - `M_BackRidgeCap` with the back-range top at 48.25.
  - `M_CentralFrontStrip` / `M_CentralParapet` fronts at u 290.85.

  They render identically (same material, same box UVs), so there is no visible flicker. Trimming the back range's body
  to v −331.0…−292.3, or dropping the deck/cap solids whose tops equal the host's flat plane, saves about 150 tris and
  avoids depth noise at distance.
- `M_CentralAttic` back face vs `M_CentralFrontStrip` back face at u 296.1 (BuffBrick vs CastStone, 6.8 m², about 0.3 m
  visible above the roof from the air): give the attic's back face `MAT_CastStone`, or move the strip's back to 296.0.
- `FAC_Terrace_Steps`: the three stacked boxes share their end and back faces (Concrete vs StonePanelGrey). Mostly
  buried, but the ends at v −333.0 / −290.3 show 0.15 m of overlap above the lawn. Build each step as its own riser +
  tread only.
- `M_CentralArcade` is an open shell (166 non-manifold edges, no back or top). That is fine for the collider, but as a
  SHADOW source it only casts from its front face. The body behind (from u 293.05) covers the shadow, so this is
  informational.

**10. Unverified / for later:**
- **Back (Kraus Campo) elevation:** the bay rhythm is assumed (no outdoor pano). If a photo turns up, check the 12-bay
  grid and the studio skylight extent.
- **Arcade vs pavilion plane:** the model has the arcade wall 1.35 m proud of the pavilion walls. This follows from the
  lidar cornice lines (central 290.85, pavilions 291.0–291.9) and assumed overhangs, and the lidar re-profile supports a
  single-plane arcade. The Jun 2013 view along the face could not resolve the 1 m step. Leave it.
- **Terrace pedestals** at both ends of the Mall terrace (visible Oct 2015, by the pavilion corners) and the brick terrace
  paving belong to the landscape pass. If a landscape spec later covers the terrace, remove `FAC_Terrace_Steps` there or
  here so they are not modelled twice.

## What is right (keep)

- The lidar fit and the roofscape: the hipped ring with its raised decks and ridge cap, the vent, the flat central
  roof with the octagonal glazed lantern and the two ridged skylights, the studio skylight band, the standing-seam ribs.
- The Mall arcade geometry: five round-arched niches, 5 m wide at 6.75 m pitch, semi-elliptic apses with half domes,
  brick archivolts, the frieze with a tablet over each arch, the entrance at terrace level, the granite base, the terrace steps.
- The pavilion fronts' composition and the north/south end elevations (the north checked head-on in Jun 2013): 6 bays,
  row structure, the door bays, the green sashes, the granite base storey riding the slope.
- Model hygiene: no buried glass, positive-volume massing solids, shared material names, budgets with ample headroom
  (14.8k tris, collider 10.2k / 16k).

## Fixes after review

Export pass, 2026-12-02. All fixes are scripted in `src/facades.py`, which is re-runnable and rebuilds the edited massing
objects from the `massing.py` constants. I ran it once on `blender/cfa.blend`, then ran verify, stats, export, pack and manifest.

| # | Sev | Defect | Fix |
|---|---|---|---|
| 1 | high | All side niches repeat the Gothic design | Each niche has its own design. **N1** Gothic: colonnettes on the dado ledge, canopy band, three figures on pedestals rising from the floor. **N2** classical aedicule: 4 octagonal columns (r 0.18) at ±1.1 / ±1.5 m on pedestals standing on the bench, block capitals, an entablature over each pair, and a fluted shell half dome (11 ribs every 15°, radiating from the back pole). **N3** entrance: coffered half dome (2 rings parallel to the arch + 8 radial ribs, MAT_CastStone, 0.12 m proud of the ideal dome) and a column on a plinth each side (r 0.2, ±1.25 m). **N4**: a faceted MAT_StoneCarved screen 0.15 m in from the apse wall, with 3 × 2 arched panels framed by a raised cast-stone arcade and a relief figure in each. **N5**: the same screen with 2 × 3 rectangular panels, each with a raised field. Each programme is ≤ ~320 tris, all in `CFA_TRIM_DETAIL` (cm_collide 0 on the collection). |
| 2 | high | Niche base bulges 0.42 m onto the terrace, collidable | The bulge is removed. Every niche floor is at the terrace (T 22.95). The arcade infill is open to the paving at all five niches. N1/N2/N4/N5 have a concave bench inside the apse: riser 0.6 m deep, seat top T + 0.48, a 0.06 m lip, then a plain cast-stone dado to T + 1.5 under a 0.3 m ledge. The decoration starts at T + 1.5. Collider walk (the built `COLLIDER_CFA` faces): nothing between the steps (u 284.8) and u 291.2. The only faces in front of the wall plane are the existing brick archivolt jambs, 0.22 m proud at the niche edges. |
| 3 | med | Courtyard faces of the pavilions lose bays | On the two courtyard faces, a bay whose attic / skylight `cover()` reaches its sill now gets its sill raised to max(lo) + 0.4, with the head fixed and a minimum of 5.5 m. Transoms and the carved spandrel keep their absolute levels (`module(kind, H, cut)`). The north face now has **3** bays (6.25 / 6.78 / 7.2 m units) and the south face **3** (7.2, 7.2, 6.25). |
| 4 | med | Back range courtyard face: wrong top storey | Rows are now `(34.6, 4.4, tall2n)` (a single tall storey, 2-light, no spandrel) and `(40.95, 1.3, pair)` squat attic pairs. There is a MAT_TerraCottaBand ornament band at 39.5–40.5 with a cast-stone moulding, modillions at 43.0–43.35 under a 0.7 m corona (43.35–44.0), and **9 bays** kept. Pair height is 1.3, not 1.4, so the head stays under `HI_WALL` 42.4. |
| 5 | med | Blank central cornice slab | `M_CentralParapet` (the blocking course) is set back to u 291.15 (`U_BLOCK`). `M_CentralFrontStrip` now starts behind the parapet (u 291.8), which also clears their coplanar fronts. `FAC_Arcade_Detail` adds the corona on the lidar line (u 290.85, 32.9–33.55), a 0.1 m cymatium, and a 0.6 m MAT_TerraCottaBand relief strip (33.85–34.45) on the blocking course. Verify is unchanged (below). |
| 6 | med | No SIGN_ panels | The five tablets are their own box objects, `SIGN_1..SIGN_5` (10 tris each, cm_collide 0, MAT_StoneCarved, in `CFA_TRIM_DETAIL`). `text`: PAINTING / SCVLPTVRE / ARCHITECTVRE. SIGN_4 and SIGN_5 are `(` notes because their wording is unconfirmed; SIGN_4 is probably MUSIC. Pack lists all five. Styling is left to `data/signs.json` at integrate. |
| 7 | low | Opaque entrance doors | The stone screen now has a real door opening (cast-stone reveals) with a dark collidable lobby face 0.17 m behind it. The doors are two glazed leaves (MAT_Glass in MAT_DarkBronze frames, 0.12 m stiles, 0.25 m bottom rail) under a tall glazed transom (3.12–3.95) with two bronze mullions. The flanking columns come from fix 1. |
| 8 | low | No head panels / downpipes | The `tall2` module has a MAT_StoneCarved head panel (0.54 m, up to the 42.5 frieze). The north face has two 0.12 m MAT_RailSteel downpipes (non-collidable), snapped to the bay gaps nearest 1/6 and 2/3 of the width. |
| 9 | low | Hygiene | Fixed: the back range wall body is trimmed to v −331.0…−292.3, so its east wall and body top no longer duplicate the pavilions' (`b.br` still spans the full range for `cover()`). Strip/parapet fronts no longer overlap. The attic's back face (u 296.1) is MAT_CastStone, like the strip behind it. `FAC_Terrace_Steps` is one closed stair with a riser and tread per step and no stacked boxes. **Not changed:** the deck and ridge-cap solids. Their tops are coplanar with the host's flat plane, but they also form the 0.8 m deck sides, so dropping them would change the roof. They have the same material and UVs, so nothing is visible. |
| 10 | low | Unverified items | No change, as the review recommended. Published sources added to the manifest: SAH Archipedia, CMU Magazine and CMU homepage, CMU digital collections, the 1991 CS Monitor piece, and the Father Pitt 2024 photo essay. The essay supports N1 Gothic, N2 classical orders and N4 Indian-style sculpture. |

**Verify after fixes** (`hero.mjs verify cfa --accept-iou "<same NOTES reason>"`): identical to the review. median |r| 0.072, p95 0.31,
bias −0.06, `iou_lidar_tolerant` 0.9357 (waived, vegetation), `iou_osm` 0.9537, lidar-only 233, model-only 0, max z 49.40,
`ok: true`.

**Stats:** 82 objects, 16,893 tris / 60k, 13 materials, glass naming ok, signs ok (5), SHADOW_CFA 411 / 3,000, COLLIDER_CFA
12,256 / 16,000 (render-minus-relief, no collapse).

**Pack** (`--glass-id`): `public/models/cfa.glb` 574.5 kB, 8 meshes, 13 primitives, 16,843 visual tris, ok.
Check renders (EEVEE, scratch only, under the render lock): Oct 2015 pano position wide, entrance close-up, N1/N2 and
N4/N5 close-ups, courtyard aerial.
