# Bellefield Hall: independent fidelity review

**Round 1**, 2026-12-11. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b`
without saving. The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `bellefield_hall`).

Plan frame from NOTES.md (TH 5.7°): `u = x cos + y sin` (E, along Filmore St), `v = −x sin + y cos` (N);
`x = u cos − v sin`, `y = u sin + v cos`. The west wall line is `u = −0.2318 v − 458.18`. Model: `BELLEFIELD_HALL` in
`blender/bellefield_hall.blend`, 25 mesh objects, 34,110 tris, 7 materials, no `SIGN_*`.

Evidence used:
- `hero.mjs stats` and `hero.mjs verify`, re-run now. verify was first run without `--accept-iou`; it failed the IoU gate
  (0.933) and overwrote verify.json. I then re-ran it with the builder's waiver text unchanged, so `hero/verify.json` is
  back to `ok: true` with the waiver. The metrics did not change.
- `renders/review/audit.py` → `audit.txt`: per-object extents against the DEM, manifold check of the massing, buried
  glass, coplanar faces across objects, and lidar-only cell classification (adapted from the boiler-plant review).
- `renders/review/collider_walk.py` → `collider_walk.txt`: builds `COLLIDER_BELLEFIELD_HALL` in memory with
  `kit.proxies.build_all`, then profiles the floor height and casts knee-height rays along walk lines to the portal (on
  axis and 1.5 m off), along the approach walk, and to the Filmore St service door.
- Headless WORKBENCH renders in `renders/review/` (made by `multi.py`): `top`, `obl000…obl315`, `w_front`, `sw_corner`,
  `s_front`, `se_corner`, `e_front`, `ne_corner`, `n_front`, `nw_corner`, `portal`, `steps`, `walk_n`, `svc_door`,
  `e_arch`, `roof`, `eave`. Note that `top.png` comes out rotated 180° (south up), because of the camera up vector.
- Google Maps 3D, viewed only and nothing saved: top-down, plus obliques from the W (90h), SW (45h), S (0h, close, used
  for the bay count) and N (180h). Street View, viewed only: Dec 2024 at 329 and 339 S Bellefield Ave (W front head-on,
  then from the SW); Nov 2024 at 4500 and 4504 Filmore St (S front, centre and east end); Nov 2024 at 307 S Dithridge St
  (E front head-on).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.065 m, p95 0.347 m, bias −0.02, 0 model-only cells, model max 28.54 against DSM max 28.57. The tolerant IoU of 0.933 misses only because of street trees and trucks outside the walls (219 cells, all in the ring; checked again below). |
| Massing | 5 | The hip-roofed tile ring (27°), the deep 1.2 m eave, the sunk court roof at 19.95, the higher east "sun roof" flat with its wall down to the court, the west inner strip, the tall SE stack and the penthouse all match the Google 3D obliques and top-down. Proportions of the court and the E flat agree within a few percent. |
| West front (main) | 4 | Matches SV well: limestone high basement, Flemish-bond brick, symmetric 3 + 3 bays, an attic frieze with 4 windows and panels on each side, a rusticated round-arched portal with the cartouche through the string course, a glazed arch over 4 doors, lanterns and dark side panels. Misses: the 2nd-floor bay just north of the portal is a louvre in reality (defect 4), and the frieze diamonds read as bright stone dots (defect 5). |
| South front (Filmore St) | 3 | Ten bays, the stair bay with its arched recess at index 7, the service door with its lamp at index 6, louvre heads over the 1st-floor windows and the wide east bay all match. But the bay module is too wide: about 5.0 m in the Google 3D head-on, against 5.4 m modelled, so the end bays sit 1–2 m too close to the corners (defect 1). The basement opening types are in the wrong order next to the door, the east bay's 2nd floor is a big louvre and not a window, and the Juliet guards are missing (defects 3, 6). |
| East front (S Dithridge St) | 5 | Five two-storey round-arched windows in arched brick recesses with keystones and apron panels, end bays with tall framed windows under blind oculi, louvred basement vents and the low (≈2.5 m) stone base. The head-on SV agrees closely. |
| North front (Winthrop St) | 3 | Assumed, as NOTES says. The Google 3D from the north (partly hidden by the Mellon Institute) shows the same frieze and a regular window rhythm, but its module is probably the same ~5.0 m as the south (defect 1). |
| Roofs | 4 | Tile courses, hip and ridge rolls, chimney caps and the eave cove all read right. Some smaller lidar features are missed: a ridge-height item in the E valley, the E flat's north edge, units on the W strip, and an oversized NW chimney box (defect 2). The court and E flat are both mid-grey; in the imagery the court is rust-brown and the E flat light grey (defect 7). |
| Entrances & street | 4 | Main portal: a landing at 5.95, then 2 risers of 0.13 and 0.15 on the axis (collider), the doors at the wall plane, and no blocking rail (rails and the centre handrail are `cm_collide = 0`). The level approach walk from the north reaches the landing with at most 0.06 m steps. The service door sits at grade + 0.02, and the collider floor there is 6.09 against a grade of 6.08. Minor: the steps run level while the sidewalk falls south, so at the south end the bottom riser is 0.26 m and the landing side is exposed 0.29 m. The walk's north end is 2–4 cm under the DEM (defect 8). |
| Ground contact | 5 | Every skin runs 0.4–2.2 m under the DEM. No glass face sits below grade (audit BURIED: none). Basement sills keep at least 0.35 m above grade. Window detail starts 1.0 m above the DEM. |
| Model quality (web) | 4 | 34,110 / 60k tris, 7 materials (one primitive each), shared names, `MAT_Glass` the only glass, and all 18 massing volumes closed with positive volume. SHADOW 306 / 3,000. COLLIDER 15,555 / 16,000 is 97 % of its budget, so any fix that adds colliding geometry has to watch it (see the notes under the defects). There are 8 degenerate faces in `M_Roof`, and many coplanar pairs, all of them hidden: back faces inside the massing, and window-head caps inside the reveals (defect 9). |
| Signage | 5 | No lettering on any front in SV, so no `SIGN_*` is right. Pitt's free-standing sign at the Bellefield/Filmore corner belongs to the landscape hand-off. |

## Lidar metrics (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.9333 | ≥ 0.97 ✘ (waived; gate passes with `--accept-iou`) |
| roof_residual_median_abs | 0.065 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.347 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 219 | all outside the walls (audit: 105 "solid > 4 m", 82 multi-return trees, 28 low, 4 DSM-only; 0 inside the footprint) |

The lidar-only classes hold up. The W "solid" cells are 1.5–7 m off the wall over the S Bellefield Ave sidewalk, where
SV shows the street-tree row. The N cells form a flat band 4.4–5.0 m above grade at v 114–118 over Winthrop St
(parked trucks, as NOTES says). None of them are under the 1.2 m eave.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The south (and assumed north) bay module is too wide: 5.4 m modelled, about 5.0 m real.**
- **Where:** `facades.py` `S_BAY = [LS / 2 + (k − 4.5) * 5.4 for k in range(10)]` (LS 55.16). The modelled bays sit at
  s = 3.28 … 51.88 from the SW corner. Affects `BELLEFIELD_HALL_FACADE_S`, `_WINDOW_DETAIL`, `_TRIM_DETAIL` (sills,
  keystones, louvres, frieze panels), and the N front, which reuses the module (12 bays at 5.4 over 65.27 m).
- **Evidence:** in a near head-on Google 3D oblique from the south (camera 40.4444, −79.95088, 0h, 65t), the 10
  second-floor windows measure 62.9 px apart (bays 0–7) and 64.5 px (bays 7–9), on an eave length of ≈725 px = 57.3 m.
  That gives a 4.97–5.1 m module, with the first window ≈5.4 m from the SW corner and the last ≈4.2 m from the SE
  corner. The stair bay (index 7) lands at ≈40.2 m from the SW corner, against 41.1 modelled, so the stair-bay and door
  positions are close; the end bays are off by up to 2.1 m (bay 0) and 0.9 m (bay 9). In the model renders
  (`s_front.png`, `se_corner.png`) the end windows crowd the corners. In SV and the obliques they have a full brick pier
  of about 4–5 m.
- **Fix:** set the module to 5.0 m and centre it slightly west of the wall centre, so the stair bay stays put:
  `S_BAY = [5.3 + 5.0 * k for k in range(10)]` (s 5.3 … 50.3; stair bay at s 40.3, door bay at s 35.3). Re-check bay 9
  against the SE corner in SV at 4504 Filmore St (it should leave ≈4.9 m). Use the same 5.0 m module on the N front:
  with 65.27 m that is 12 bays with ≈5.1 m margins, or 13 bays if the margins come out under 3 m. The 180h oblique shows
  a regular ~5 m rhythm but no countable end. The frieze panels follow the bay midpoints automatically. The collider is
  at 15,555 / 16,000, but moving openings does not change its triangle count.

**2. Lidar roof features are missed or oversized (the verify worst cells).**
- **Where / evidence** (world x, y → plan u, v; lidar against model):
  - E valley between the east flat and the E wing, u −434.5…−433.1, v 81.6…89 (worst cells (−441, 43…46), (−440, 38)):
    lidar 23.84–24.08 against model 22.58–22.84, 1.0–1.5 m higher over ≈7 m of valley. Probably a cross-over curb or
    crickets, or a ridge-height vent run, in the 1 m gutter. NOTES blames DSM resolution, but 4 adjacent cells 1.5 m high
    is more than blur.
  - The east flat's north edge, u −444…−440, v ≈99.2 (cells (−448…−450, 55), (−442, 55)): lidar 23.64–23.69 against
    model 22.6–22.7. The 23.85 flat (or a parapet on it) runs ≈1 m further north than `M_Roof`'s v 99.2.
  - W inner strip near the NW inner corner, u −468.7…−467.6, v 92…99 (cells (−476, 51), (−475, 51), (−476, 52),
    (−475, 45)): lidar 22.9–23.4 against model 21.9–22.7. These are the rooftop units seen in the Google top-down along
    the court's W edge.
  - `M_Chimney_NW` (u −474.3…−470.0, v 101.2…104.8, top 26.2), cell (−478, 57): the model is 26.24 where the lidar is
    25.26, so the box is too big. NOTES already suspects two stacks.
- **Fix:** in `massing.py`:
  - Add `M_ValleyCurb_E`, u −434.6…−433.2, v 81.5…89.0, top 23.9, `MAT_RoofMembraneDark`.
  - Extend the east flat (and its 0.85 m step) to v 100.0, or add a curb box u −444…−440, v 99.2…100.0, top 23.7.
  - Add 2–3 unit boxes `M_Unit_WStrip_*` on the W strip at v 92…99, top ≈23.3.
  - Split `M_Chimney_NW` into two stacks, each ≈1.6 × 1.6, at the two 26.2 maxima in `_pts.npy`, leaving the cell at
    (−478, 57) clear.
  
  Re-run verify. The worst-cell list should then be just tree edges.

### LOW

**3. South basement opening types next to the service door are in the wrong order, and the S/E 1st-floor guards are
missing.**
- **Where:** `facades.py` south loop, `basement_window(..., "louvre" if k in (3, 5) ...)`. Bays from the west, index 0–9;
  door at 6.
- **Evidence:** in SV (4500 Filmore St, Nov 2024) the bay just west of the door (index 5) is a glazed basement window
  with an AC unit. Index 4 is the louvre, and index 3 has a projecting steel exhaust hood. East of the door: the stair
  bay (7) has a dark louvre or grille, 8 a window, 9 the big grille (modelled). The S 1st-floor windows (and the E
  end-bay windows) also carry low black iron guard rails across the sill.
- **Fix:** louvres at k in (4,), glass at 5, and a hood at 3: a 1.6 × 0.6 × 0.5 m `MAT_DarkBronze` box sloping out
  from the head, in `_TRIM_DETAIL`. The stair bay (7) becomes `louvre`. For each S 1st-floor window add a
  `MAT_DarkBronze` rail (2 bars at sill + 0.1 / + 0.45 and posts every 0.5 m), 0.12 m proud, in `_TRIM_DETAIL`
  (`cm_collide = 0`).

**4. The W front 2nd-floor bay just north of the portal is a louvre panel, not a window.**
- **Where:** W front, s = SCW − 7.8 = 14.58 from the NW corner (plan v ≈ 95.75, u ≈ −480.4), 2nd floor 15.30–17.00.
- **Evidence:** in both W SVs (Dec 2024) the window at that position is filled with a white horizontal louvre. The
  2nd-floor window south of the portal at +7.8 is glazed.
- **Fix:** replace that `sash(...)` with `louvre(frW, SCW − 7.8, 1.8, 15.30, 17.00, WHITE)`, keeping the sill.

**5. The attic-frieze panels read as bright stone dots, but the real ones are patterned brick.**
- **Where:** `frieze_panel()` on all four fronts: five `MAT_Limestone` diamonds at w + 0.03 on a brick panel.
- **Evidence:** at SV zoom the panels are recessed brick panels laid in a diamond/lozenge (diaper) pattern of darker
  headers inside a thin stone frame. From the street they read as a dark textured panel, not as a row of white
  lozenges.
- **Fix:** keep the stone frame. Make the diamonds a brick diaper: 2 rows of 6–7 interlocking lozenge outlines
  (0.05 m wide strips) in `MAT_BrickRed`, 0.02 m proud of a panel recessed 0.04 m. Or drop the diamonds and recess the
  panel 0.05 m. This roughly halves the panel triangles.

**6. The east bay of the south front has a large louvre on the 2nd floor.**
- **Where:** S bay 9 (`S_WIDE`), 2nd floor `sash(frS, sc, 2.6, *F2, cols=3 ...)`.
- **Evidence:** in SV at 4504 Filmore St, that opening is a large louvred panel, about the full 2.6 m width and 1.4 m
  high, in a stone frame. The 1st floor below it is the 3-light window, as modelled.
- **Fix:** replace that sash with `louvre(frS, sc, 2.6, F2[0], F2[1], BRONZE)`.

**7. Roof flats are one grey, but the court is rust-brown.**
- **Where:** `M_Base` court top (19.95) and `M_Roof` flats, all `MAT_RoofMembraneDark`.
- **Evidence:** the Google top-down and the 45h/90h obliques show the court roof in a rust/brown coating, while the east
  flat and the W strip are light grey. It shows from Heinz Chapel's tower and the Cathedral of Learning.
- **Fix:** optional, and limited by the material budget (7 used, 8 max). Either put the court top on `MAT_RoofTileRed`
  (close in hue), or add a shared `MAT_RoofMembraneBrown` as the 8th material.

**8. The steps don't follow the falling sidewalk, and the approach walk's north end is under the DEM.**
- **Where:** landing and steps in `facades.py` (`ext_wz(FP, frW, ...)`, s SCW ± 4.5); walk `WALK0 … SCW − P_RO − 0.3`,
  top 5.93.
- **Evidence:**
  - DEM at the step foot (w 2.3): 5.54 at the S end (v 83.65), 5.64 on the axis, 5.79 at the N end. The tread is at
    5.80 everywhere, so the bottom riser is 0.26 at the S end, 0.15 on the axis and ≈0.0 at the N end. The landing's
    exposed S side is 0.29 m. All of these are walkable (≤ 0.35).
  - At v 97–98.5 the DEM at the walk's outer edge is 5.93–5.97, against the walk top at 5.93, so the walk is 0–4 cm
    under the terrain and may flicker against it.
  - SV also shows a stone block or planter at the S end of the landing and a rail on that side.
- **Fix:** split the lower step into a tapered block whose foot follows `grade()`, keeping each riser ≤ 0.2. Or add a
  third riser on the S half where grade < 5.65. Raise the walk to max(5.93, grade + 0.03) at its north end and taper it
  into the sidewalk. Optionally add a 0.6 m stone block at the landing's S end (it collides; check the collider budget).

**9. Hygiene.**
- 8 degenerate faces (area < 1e-6) in `M_Roof`: run `bmesh.ops.dissolve_degenerate` (dist 1e-4) at the end of
  massing.py.
- The coplanar pairs in `audit.txt` are hidden, so they are a nit:
  - inward-facing skin backs inside the massing, e.g. brick against limestone at the water table, normal (0.95, 0.32);
  - basement-window head caps at 8.65 (glass against `MAT_TrimWhite`, normal +z) inside the reveal;
  - `M_Base` tops at 21.4 under `M_Roof`.
  
  None of them faces the street, so nothing needs changing unless a later pass makes the skin thinner.
- verify.json's waiver text says "224 lidar-only cells"; the facade-pass model gives 219. Update the number at the
  next `--accept-iou` run.

### Noted, not defects
- Window AC units (many on the W, S and E fronts in SV) are not modelled. That is right: they are tenant clutter.
- The portal's dark panels beside the doors are black in SV, so dark bronze is acceptable.
- The two Bellefield Ave street lamps, the planting bed along the W base south of the portal, the bike racks and the
  Pitt sign are landscape items (NOTES hand-off).
- The E front attic may have a 6th window over the north end bay (SV at 307 S Dithridge St is too wide-angle to be
  sure). Leave it as is.
- The W front: the module of ±7.8/13.0/18.2 and the 4 attic windows on each side agree with both SVs.
- The `top.png` review render is rotated 180°; this is a camera artefact of `multi.py`, not the model.

## Fixes after review

Export pass, 2026-12-11. Every fix lives in `src/massing.py` / `src/facades.py` (both still re-runnable;
pre-fix copies are `src/*_preexport.py.bak`). `facades.py` re-runs the massing in-process and saves the .blend.

| # | Defect | Fix | Result |
|---|---|---|---|
| 1 | S/N bay module 5.4 m | `S_BAY = [5.3 + 5.0 k]` (s 5.3 … 50.3; door bay 35.3, stair bay 40.3), `N_BAY` on the same 5.0 m module (12 bays, 5.1 m margins). The frieze panels follow the bay midpoints. | Corner piers are now 4.6 m (W) and 3.4 m (E, wide bay) from window edge to the corner (`renders/fix/s_front.png`, `se_corner.png`). |
| 2 | Lidar roof features | Checked each one against 0.25 m point grids (`src/grid2.py`) before changing anything. **NW chimney:** split into `M_Chimney_NW` (u −473.6…−471.6, v 102.4…104.4, 26.2) and `M_Chimney_NW2` (u −471.5…−469.7, v 100.8…102.5, 26.0). The old box's 1 m overshoot at (−478, 57) is gone. **W strip:** added `M_Unit_WStrip_N` (u −469.4…−467.75, v 97.9…99.0, 23.88) and `M_Unit_WStrip_S` (u −468.4…−467.3, v 91.2…92.6, 23.4), and extended the strip north to v 99.2, where the points still read 22.8. **E valley:** the point medians over u −434.5…−433.9 read 22.8–23.1, not 23.9, so the proposed 23.9 curb would be wrong. It is a flat gutter, now `M_Gutter_EValley` (top 22.95). The remaining worst cells (−441, 43…45) and (−440, 38) sit at u −434.45, where a 1 m DSM max cell straddles the 0.9 m step from the 23.89 flat. **E flat N edge:** the points put the edge at v 99.2–99.3 (the next row at v 99.5 is the slope at 22.9). The flat now ends at v 99.3; extending it to v 100 would bury the slope. The cells at v 99.2–99.4 are the same edge aliasing. | Roof median 0.065, p95 0.347 → **0.328**, bias −0.02, 0 model-only cells. |
| 3 | S basement order, hood, guards | Louvres at k 3, 4 and the stair bay 7; glass at 5. A 1.6 m steel exhaust hood over k 3 (`_TRIM_DETAIL`). Black 2-bar guard rails with posts every ~0.5 m on all nine S 1st-floor sills and both E end-bay sills (`_TRIM_DETAIL`, non-colliding). | |
| 4 | W 2nd floor N of portal | White louvre (`louvre(frW, SCW − 7.8, 1.6, F2, WHITE)`), sill kept. 1.6 m fills the existing opening. | |
| 5 | Frieze diamonds | Dropped the stone lozenges. The panels are now brick inside the 0.04 m-proud stone frame, which is how they read from the street. | Model 34,110 → 32,982 tris net over all fixes |
| 6 | S wide bay 2nd floor | Bronze louvre panel 2.6 m wide. | |
| 7 | Court roof colour | Court top faces of `M_Base` → `MAT_RoofTileRed` (rust-brown; no 8th material). The E flat and W strip stay `MAT_RoofMembraneDark`. | 7 materials |
| 8 | Steps vs falling sidewalk; walk under the DEM | The 2nd step now wraps round the landing's S end. A 3rd step (tread 5.651, over grade 5.51) runs along the S half from s SCW+2.0 and wraps the S end too. The approach walk is 5 segments, each at max(5.93, grade + 0.03): 5.963 / 5.938 / 5.93 / 5.942 / 5.965. | Collider walk (`renders/fix/collider_walk_fix.txt`): on axis 2 risers of 0.15; 3.5 m S of axis 3 risers 0.04 / 0.14 / 0.15; approach walk max +0.07; service door at grade. Every line stops at the door or wall plane. |
| 9 | Cleanup | `dissolve_degenerate` after every massing boolean. Box-projected UVs (1 unit = 1 m) on the massing meshes too, so every mesh now has UVs. Verify waiver count 224 → 219. | |

After the fixes: `hero.mjs verify --accept-iou` passes (ok true; tolerant IoU 0.9333 is still the only missed target,
with the same 219 tree/vehicle cells outside the walls). `hero.mjs stats`: 32,982 tris, 7 materials, SHADOW 358 / 3k,
COLLIDER 15,567 / 16k, not collapsed. Pack: `public/models/bellefield_hall.glb` 865.3 kB, 7 meshes / 7 primitives,
glass ids baked (54 open / 1,828 punched glazing tris), ok. Check renders: `renders/fix/` (s_front, se_corner,
w_front, steps, obl045).
