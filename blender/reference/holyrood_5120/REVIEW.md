# 5120 Holyrood Road: independent fidelity review

Reviewer pass 3, 2026-12-10. I did not build this model. I only reviewed it and changed nothing in it. Every probe and
render ran from read-only scripts in Blender `-b`, and none of them calls `save_mainfile`. Scripts in `renders/review/`:
- `rv_audit.py` (adapted from the Spirit House review) writes `audit.txt`. It checks:
  - every object's bounds in grid G, its bottom against the DEM, materials, `cm_collide` and UVs
  - massing closure (non-manifold edges, signed volume)
  - buried glass / door faces
  - polygon-clipped coplanar overlaps across objects and materials
  - skin faces whose outward ray hits geometry within 0.5 m
  - a 0.25 m top-down ray grid over the whole complex, looking for roof holes, and W-E rays through the main block
- `probe.py`: dumps the faces of any object inside a grid-G box (`-- u0 u1 v0 v1 z0 z1 [name]`).
- `multi.py`: WORKBENCH renders:
  - `top` and 8 obliques `obl000` … `obl315` (55 m out, 40 m up, named by the world heading the camera looks toward)
  - eye level: `n`, `nw`, `w`, `sw`, `s`, `se`, `e`, `ne`, `garage`, `terrace`, `portico`, `cons`, `pav`
  - close-ups from above: `roof_n`, `roof_s`, `deck`, `carport`, `wing_ne`
  - contact sheets `obl_sheet.png`, `eye_sheet.png`, `close_sheet.png` (`sheet.py`)

Every render run and both Chrome sessions held a `render-lock.mjs` slot (owner `holyrood_5120`); all slots were
released.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md: origin (562, 40),
rotated −13.2°, `u = dx cos + dy sin` (+u ESE, along the long axis), `v = −dx sin + dy cos` (+v NNE, toward Holyrood
Rd). The model is `HOLYROOD_5120` in `blender/holyrood_5120.blend`, built by `src/massing.py` and `src/facades.py`:
62 mesh objects, 16,682 tris, 7 materials, no signs.

Evidence used:
- `hero.mjs verify holyrood_5120` and `hero.mjs stats holyrood_5120`, re-run. Both match the facade pass.
- `rv_audit.py`, `probe.py` and the renders above.
- Google Maps, Dec 2026, looked at only (nothing saved or traced):
  - satellite top-down at ~70 m
  - 3D obliques from the S (heading 0, two distances, plus a close one at heading 10 onto the E end pavilion), from
    the N (heading 180, plus a close one onto the N dormers and the deck), from the W (heading 90) and from the E
    (heading 270)
  - I did not re-walk the Street View user photospheres the builder used (Holyrood Rd has no car coverage); the N and
    W fronts are checked against the 3D obliques instead.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.10 m, p95 0.36 m, bias −0.06 over 150 cells; `cells_model_only_beyond_1m` 0; model max Z 59.66 vs DSM 59.76 (chimney tops). The Google top-down and obliques line up with the model plan: the U-shaped main block with the garden room in the recess, the L-shaped service wing reaching toward Holyrood Rd, the terrace, the garage, the SE pavilion and the detached carport NE of the garage. No OSM neighbour overlaps the model (nearest: way/544174217 from v −14.9 at u 17.5+, way/544174245 from u 28). |
| Massing | 4 | All volumes come from lidar fits and agree with the obliques: hipped main roof truncated to a membrane deck, the two end-pavilion hips with valleys on the recess side, three dormers per long slope, four tall stacks, the flat portico, the one-storey garden room, the hipped service wing / garage / SE pavilion, the open carport. All 31 massing volumes are closed (0 non-manifold edges, positive volumes). One point off: the dormer roof form is wrong (defect 1), the deck plant is one housing block where Google shows four free-standing fan units, and `M_Pavilion_Porch` is a solid brick box under a roof that the lidar only shows as a flat top (NOTES.md: "uncertain"). |
| N front (Holyrood Rd) | 4 | Matches the Google N oblique: five bays, the flat white portico (no pediment) with sidelights, the tall round-headed stair window E of it with a keystone, 6/6 sashes with black shutters, the modillion cornice, three dormers over bays −12.6 / portico / −3.6, downspouts. One point off for the dormer roofs (defect 1). |
| W end (Parish Ln) | 4 | Five bays on both floors with shutters; the Google W oblique shows the ground-floor row the builder could not see through the conifers, and it agrees. Plain end wall, chimney rising behind the cornice. |
| S garden front | 3 | Garden room: 7 glazed bays on the S face and 3 per side, white piers and frieze, flat roof: right. Recess wall: 3 upper windows under the S dormers: right. But the roof carries **six** skylights in two rows of three, not four (defect 3), and the E end pavilion's S face has **three** bays with a round-headed centre French door, not two (defect 2). |
| E side / service buildings | 3 | Plausible and consistent with the E and S obliques (French doors and the white canopy on the main E wall, terrace, wing windows, garage doors, SE pavilion), but every opening on the wing, link and pavilion is assumed, the wing's S face has a small white glazed bay at the terrace's NE corner that is not modelled (defect 6), and the porch box S of the pavilion is a guess. |
| Roofs | 4 | Slate hips, membrane deck with a white curb, chimney caps with a cement wash, garden-room coping. The 0.25 m top-down ray grid over the complex finds **0 holes** (first hits: slate 6,857, membrane 3,531, white 1,075, concrete 325, bronze 211, glass 100, brick 87). One point off for the dormer tops (defect 1) and the simplified deck plant (defect 5). |
| Ground contact | 5 | Every skin and massing base is 0.2–2.2 m into the DEM. The audit finds no buried glass or door; the only `BURIED` hits are the four carport posts, which are meant to go into the ground. Portico floor at 47.55 with two steps to the drive, French doors 0.3–0.4 m over the terrace and lawn, the pavilion's lower-storey windows follow the falling ground. |
| Model quality (web) | 4 | `hero.mjs stats` passes every check: 16,682 of 60k tris; glass naming ok (`MAT_GlassDark` is the only non-culled material); SHADOW 632 of 3,000 (31 massing objects); COLLIDER 8,852 of 16,000; `F_Trim_detail` has `cm_collide = 0`; every mesh has UVs; no degenerate faces; 7 materials (≤ 8 meshes after pack). No inward-facing skin faces (the 95 ray hits are all rays from glass or brick into the back faces of frames, shutters and muntins). One point off for the door-reveal z-fighting (defect 4). |

## Lidar metrics

`hero.mjs verify holyrood_5120`, re-run 2026-12-10, unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.10 m (150 cells) | ≤ 0.3 gate ✔, ≤ 0.15 target ✔ |
| roof_residual_p95_abs | 0.36 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.06 m | |
| iou_lidar (raw) | 0.6634 | |
| iou_lidar_tolerant | **0.7732** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.7759 | (OSM omits the garden room and the carport, and has a wrong 3.3 m notch: NOTES.md) |
| cells lidar-only > 1 m | 254 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 59.66 / 59.76 | |

**IoU gate miss: the waiver is fair.** I spot-checked the verify's lidar-only samples in grid G against the Google
3D views: (566, 47) → u 2.3, v 7.7, the tree at the main block's NE corner; (544, 53) → u −20.5, v 8.6, the tall clipped
hedges and tree on the Parish Ln / Holyrood Rd corner; (563, 24) → u 4.6, v −15.4, the big trees on the falling lawn
SE of the garden room; (583–588, 23–36) → the trees E and SE of the pavilion. Every one is vegetation in the obliques,
and the builder's `src/iou_cells.py` classes all 254 cells as crowns or inside crown clusters. No structure is
missing. The worst roof cells (557–559, 38–40; 547–548, 41) are where the four deck fan units and white hatches stand
above the single HVAC block (defect 5), and (580–582, 34–35) is the SE pavilion's ridge; none is over 0.75 m.
Suggested reason for the export lane (as in NOTES.md): "trees and clipped hedges round the house: all 254 lidar-only
cells are vegetation (in-cell range 1-11.6 m); cells_model_only_beyond_1m 0".

`hideProcedural`: none needed.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. All six dormers have the wrong roof: they are white segmental-arched (curved) dormers, not slate hips.**
- **Where:** `M_Dormer_N1` / `N2` / `N3` (u −12.60 / −7.91 / −3.27, face v 5.45) and `M_Dormer_S1` / `S2` / `S3`
  (u −11.27 / −7.81 / −4.40, face v −7.62), massing in `src/massing.py`; their tops are hipped `MAT_Slate` from the
  eave z 56.05 (h 9.05) to z 56.38 (h 9.38). The facade pass adds only the window and frame.
- **What Google shows:** the close N oblique (heading 180) and the S obliques show every dormer as a white box with
  white cheeks and a **curved (segmental-arch) white roof** over a 6/6 window. In the top-down they read as six light
  squares on the dark slate. The model's grey hipped tops read as small slate pyramids, a clearly different shape and
  colour on both main elevations.
- **Fix:** in `massing.py`, replace each dormer's hipped top with a segmental barrel roof running back into the main
  slope: springing at about h 9.00 on the cheeks, crown h 9.40 (inside the lidar tops p50 9.27, max 9.35–9.50, so the
  fit holds), 10–12 segments across the 1.7 m width, `MAT_TrimWhite` (or a light lead grey if a separate material is
  wanted). Make the cheeks `MAT_TrimWhite` as well, and add a thin white arched moulding over the window in
  `facades.py`. Re-run verify; roof p95 should not change by more than a few cm.

**2. The E end pavilion's garden (S) face has three bays with a round-headed centre French door; the model has two.**
- **Where:** `F_PavE_S_skin` (u −2.27..4.77, v −11.07..−10.95): French doors at u −0.40 and 2.95 (`FD` 47.57–50.30) and
  upper sashes over them (`UF` 51.70–53.45). `F_PavW_S_skin` (u −20.57..−13.93) mirrors it at u −18.85 / −15.65.
- **What Google shows:** the close S oblique (heading 10) onto the E pavilion: upper floor, three windows with black
  shutters, the centre one a little wider; ground floor, a tall window each side and in the centre a French door with
  a **round-headed fanlight**. The W pavilion is partly behind trees in every view; assume it is symmetric.
- **Fix:** in `facades.py`, give each pavilion three bays at u ≈ centre − 2.0 / centre / centre + 2.0 (E pavilion
  centre 1.25: −0.75, 1.25, 3.25; W pavilion centre −17.25: −19.25, −17.25, −15.25). Ground floor: tall sashes
  (1.05 wide, sill ≈ 47.75, head 50.30) in the outer bays, and a 1.25 m French door in the centre with a round head
  (reuse `stair_window()`'s arch: spring ≈ 50.30, crown ≈ 50.92 with a keystone). Upper floor: three sashes, the
  centre one ≈ 1.25 wide, all with shutters. Keep the E pavilion's E-most bay clear of the garden-room roof edge at
  u −1.25.

**3. The garden-room roof has six skylights (2 × 3), not four (2 × 2).**
- **Where:** `F_Roofs`, the raised skylights at u −11.20 / −4.55 × v −13.70 / −10.30 (curb z 50.90–51.04, glass to
  51.14).
- **What Google shows:** the top-down and the S obliques show two rows of three equal skylights, evenly spaced across
  the roof.
- **Fix:** in `facades.py`, put the skylights at u ≈ −11.5, −7.6, −3.7 and v ≈ −13.8, −10.5 (same 1.5 m curb, 1.3 m
  glass). Pure trim, so no lidar change.

### LOW

**4. Door jambs and heads z-fight with the brick reveals at every door.**
- **Where:** `door()` in `facades.py`: the jamb boxes `a − 0.08..a` and `b..b + 0.08` and the head box `zh..zh + 0.08`
  (w GW..OFF + 0.04) share their inner faces with the skin's reveal faces at s = a, s = b and z = zh, facing the same
  way. Probed on the SE pavilion's W door: `F_Trim_detail` white jamb face at v −2.70 (normal −v, u 16.14..16.285,
  z 47.25–49.45) on top of the `F_Pav_W_skin` brick reveal at v −2.70 (normal −v, u 16.18..16.30). The audit lists
  the same pattern at the main N door (u −8.35, head z 50.32, 0.126 m²), both garage door heads (u 16.70 / 20.35,
  z 48.37, 0.196 m² each) and the wing service door.
- **Fix:** run the jambs 0.01 m into the opening (`a − 0.08..a + 0.01`, `b − 0.01..b + 0.08`) and drop the head box
  to `zh − 0.01`, or stop the trim boxes at w = OFF and let the reveal show. Do the same for the garage door head
  (`Wg_n.box(... zt, zt + 0.10 ...)`).

**5. Deck plant: one housing block instead of four free-standing fan units, and the roof hatches are missing.**
- **Where:** `M_Deck_HVAC` (u −9.05..−3.05, v −2.60..−1.15, z 57.80–58.60) with four flat `MAT_DarkBronze` grilles on
  top.
- **What Google shows:** four separate round/octagonal fan units standing on the membrane, and four or five white
  hatch / skylight boxes on the deck (near u −16, v 0; u −2, v −3; u 0, v −1).
- **Fix:** optional. NOTES.md already records that splitting the block into four octagons raised p95 by 0.01 m; the
  units could live in `F_Trim_detail` as visual-only octagons (`cm_collide = 0`) with the housing block lowered to a
  0.2 m plinth, and the hatches as small white boxes. No change to the lidar fit is needed for the review to pass.

**6. Small white glazed bay on the service wing's S face is not modelled.**
- **Where:** the wing's S face over the terrace, near its E end (about u 9.0–10.0, v 0.99, ground floor), next to the
  link; `F_Wing_S_skin` has French doors at u 6.20 / 8.60 there.
- **What Google shows:** the S and E obliques show a small white-framed glazed box (bay or vestibule) projecting from
  the wing at the terrace's NE corner, beside the French doors.
- **Fix:** optional. A white glazed box about 1.0 × 0.8 m in plan and 2.6 m tall, `MAT_TrimWhite` frame with
  `MAT_GlassDark`, in `facades.py`.

**7. `M_Pavilion_Porch` is a solid brick box; record it as assumed.**
- **Where:** `M_Pavilion_Porch` (u 16.3..20.0, v −8.0..−5.9, z 44.78–49.72, `MAT_BrickRed` + membrane top).
- **What is known:** the lidar shows only a flat sd-0 top at h 2.72; the obliques do not show its sides (trees). It
  reads as a blank brick block in the `se` and `pav` renders. It may be an open porch or a deck on posts.
- **Fix:** no change unless better evidence turns up; put "flat-roofed structure S of the SE pavilion modelled as a
  closed brick block (lidar top only, sides unseen)" in the manifest `note`, together with the other assumed
  openings (service wing, link, pavilion, garage E face).

## Things checked and found correct

- **N front layout against the Google N oblique:** five bays, the portico position (centre u −8.35, 0.45 m W of the
  roof axis, as NOTES.md says), the stair window E of it, and the dormer positions over bays −12.6 / portico / −3.6.
- **W end:** five bays on both floors; the ground row the builder had to assume is visible in the W oblique.
- **Garden room:** 7 + 3 + 3 bays, white piers and frieze, flat roof with coping, one step up from the terrace.
- **Recess wall:** three upper windows under the S dormers.
- **Carport:** open, a dark hipped canopy on four posts, NE of the garage (top-down and E oblique).
- **Window frames vs. glass and reveals:** the audit's glass/trim and reveal/trim "coplanar" pairs are back-to-back
  faces (the frame's back face against the glass, the frame box's outer side against the reveal; probed at the W wall
  window v 0.40, z 51.70–53.45 and the W pavilion's upper sash u −18.85). They are culled from outside and do not
  flicker.
- **Massing overlaps:** `M_Main_Roof` / `M_Main_Roof_BayW` / `BayE` share slate slopes and their trim bands
  (same material, same box UVs), and `M_EastWing_Roof_W` / `_E` share a slope; these are coincident same-material faces
  of intersecting hip volumes and render identically.
- **Openings vs. grade:** no glass or door below the DEM; the garden room's floor (47.40), the main French doors
  (47.57) and the pavilion W door (47.25) all sit at or just above the terrace / lawn.
- **Proxies:** SHADOW from the 31 massing volumes (632 tris), COLLIDER render-minus-relief (8,852 tris, 646 relief
  parts dropped), so trim never collides.

## Fixes after review (export pass, 2026-12-10)

Scripts backed up first as `src/massing_preexport.py.bak` and `src/facades_preexport.py.bak`. Both scripts are still
re-runnable: `facades.py` re-execs `massing.py`, rebuilds every facade collection, box-UVs every mesh (1 unit = 1 m),
runs the lidar check and saves.

1. **Dormers (medium): fixed.** `massing.py` `barrel()`: each of the six dormers now has a white (`MAT_TrimWhite`)
   segmental barrel roof, spring h 9.00, crown h 9.40, 12 segments across 1.9 m (0.1 m overhang on the cheeks and the
   face), running back into the main slope. The cheeks were already white. `facades.py` `dormer_arch()` adds a thin
   white arched moulding on each barrel's front edge. Isolated test: the dormer change alone leaves p95 at 0.36.
2. **End pavilions' S faces (medium): fixed.** `pavilion_s()`: three bays per pavilion, E at u -0.75 / 1.25 / 3.25 and
   W at -19.25 / -17.25 / -15.25. Outer ground-floor bays are tall sashes, 1.05 m wide, Z 47.75-50.30. The centre is a
   1.25 m French door with a round-headed fanlight: spring 50.30, crown 50.925, with radial bars, a transom bar and a
   keystone. That arch comes from the new `arch_head()`, which `stair_window()` now shares, so the stair window is
   unchanged. Upper floor: three shuttered sashes, the centre one 1.25 m wide, with 0.38 m shutters so neighbouring
   shutters don't overlap. The E pavilion's W window clears the garden-room skin (u -1.38) by 0.1 m.
3. **Garden-room skylights (medium): fixed.** Six skylights in two rows of three: u -11.5 / -7.6 / -3.7, v -13.8 /
   -10.5, with the same 1.5 m curb and 1.3 m glass.
4. **Door trim z-fight (low): fixed.** In `door()`, the jambs now run 0.01 m into the opening (`a - 0.08..a + 0.01`,
   `b - 0.01..b + 0.08`) and the head box starts at `zh - 0.01`, so the brick reveal faces sit inside the trim. The
   garage door heads start at `zt - 0.01`.
5. **Deck plant (low): fixed, at a small lidar cost.** `M_Deck_HVAC` is now a plinth to h 11.35 (`HVAC_PLINTH`). Four
   free-standing octagonal fan units (casing, rim, dark grille; tops at h 11.70) are in `F_Trim_detail`, so they are
   visual only and don't collide. Four white roof hatches (0.9 m, 0.3 m tall) sit at u -16 v 0, u -2 v -3, u 0 v -1 and
   u -12.5 v 1.2. Roof p95 goes from 0.36 to 0.39 because the 1 m cell-centre ray at (556, 40) now lands between two
   units, on the plinth. I tried plinths at 11.15, 11.35 and 11.45 and unit tops from 11.60 to 11.87: none did better
   than 0.39, and taller units made it worse (0.41). The p95 target is 1.0 m.
6. **Glazed bay on the wing's S face (low): fixed.** `F_Wing_GlazedBay` (FACADE_E) sits in the corner between the
   wing's S face and the link's W face, at u 9.22-9.98, v 0.17-0.87, clear of the French door at u 8.60. It has a white
   plinth and roof, double-sided glass kept 0.01 m off every coplanar face, and white corner posts, a mullion and
   transom rails in the trim.
7. **Pavilion porch block (low): no model change.** The manifest `note` records it as assumed (closed brick block,
   lidar top only), along with the other assumed openings (service wing, link, SE pavilion, garage E face, W pavilion
   S face mirrored from the E one).

**After the fixes:** `hero.mjs verify` gives roof median 0.102 m, p95 0.391 m, bias -0.06, 0 model-only cells,
`iou_lidar_tolerant` 0.7732 (unchanged; the vegetation waiver was passed with `--accept-iou`), and model max Z 59.66
against a DSM max of 59.76. `hero.mjs stats` is ok: 19,342 triangles (massing 872), SHADOW 872 / 3,000, COLLIDER
11,090 / 16,000 with no collapse, glass naming ok. Pack (`--glass-id`) is ok: 585.3 kB, 7 meshes / 7 primitives,
7 materials. Check renders (WORKBENCH, under the render lock) are in `renders/export/`.
