# Ruskin Hall: independent fidelity review

**Round 1**, 2026-12-11. I did not build this model and changed nothing in the .blend. Every probe ran in Blender `-b`
without saving. The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `ruskin_hall`).

Plan frame from NOTES.md (TH 43.6°): `x = u cos − v sin`, `y = u sin + v cos`; u runs NE along the S wing, v NW.
The annex grid (s, t) is turned PH −24.5° from (u, v). Model: `RUSKIN_HALL` in `blender/ruskin_hall.blend`,
114 mesh objects, 27,312 tris, 7 materials, no `SIGN_*`.

Evidence used:
- `hero.mjs stats` and `hero.mjs verify`, re-run now. verify was run with the builder's `--accept-iou` text unchanged,
  so `hero/verify.json` is rewritten with the same metrics and `ok: true`.
- `renders/review/audit.py` → `audit.txt` (adapted from the Bellefield Hall review): per-object extents against the
  DEM, manifold check of the massing, buried glass, coplanar faces across objects, and lidar-only cell classification
  (`lidar_only.json`).
- `renders/review/collider_walk.py` → `collider_walk.txt`: builds `COLLIDER_RUSKIN_HALL` in memory with
  `kit.proxies.build_all`, profiles the floor height and casts knee-height rays along walk lines to the main entrance
  (on axis, 1.5 m N and 1.8 m S), along the court walk from Ruskin Ave, to the annex door (on axis and ±0.9 m) and to
  the service opening.
- Headless WORKBENCH renders in `renders/review/` (made by `multi.py`): `top`, `obl000…obl315`, `w_court`, `main_ent`,
  `steps`, `sw_corner`, `s_wing`, `drive_east`, `service`, `annex_front`, `annex_door`, `annex_se`, `e_court`,
  `n_face`, `nw_corner`, `roof`, `sw_close`.
- Google Maps, viewed only and nothing saved: satellite top-down; 3D obliques from the S (0h), SW (45h) and NE (225h),
  each zoomed on the roof; Street View Aug 2021 from Ruskin Ave (pano `FgaDyBo2…`, headings 50–52, the W court and the
  main entrance, zoomed); Street View Nov 2024 from N Bellefield Ave (pano `VZWhgMY2…`, heading 275 for the annex front
  and door, zoomed; heading 232 along the drive).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.04 m, p95 0.19 m, bias +0.03, 0 model-only cells, model max 46.39 against DSM max 46.43. The tolerant IoU of 0.880 misses the target only because of trees outside the walls: all 292 lidar-only cells are in the 6 m ring and none is inside the footprint (audit: 226 multi-return, 41 single-return "solid" 4–13.7 m above grade, 12 low, 6 high crowns, 7 DSM-only). By position, 131 are W of the W wall (Ruskin Ave trees), 94 in the W court, 61 in the E court and on N Bellefield, 6 elsewhere. The SV and the 3D obliques show big trees in exactly those places. The waiver holds. |
| Massing | 5 | The plan (long S wing to the skewed 1925 annex, W spine with the two W wings forming the Ruskin Ave court, the E court open to the ISB, the light-well notch) matches the satellite top-down and all three obliques. Penthouse positions and sizes match the roof objects in the obliques. |
| W court / main front (Ruskin Ave) | 3 | Limestone base to the 2nd-floor sill, round-arched ground-floor windows with keystones, base cornice with balustrade panels, brick above, main cornice and attic: all match SV. But the spine's column layout and the porch are wrong (defect 1): a centre pair column and singles at ±2.6/±5.8 are modelled, while SV shows two hooded singles close to the axis, 3-light windows at about ±4 m, and a narrower porch. The ground-floor openings around the porch are also different. |
| Annex front (N Bellefield Ave) | 4 | Six window columns, the two-storey limestone base, the black iron balconettes on the 1st floor, the balustrade panels on the base cornice and the recessed single door under column 4 all match SV (Nov 2024). The ground-row windows sit too low (defect 4). |
| S wing (drive / Music lot) | 4 | Buff brick, dense paired and single double-hung windows, a raised-basement row where the drive falls, the main cornice and attic row, the two-bay service opening near the E end: all agree with SV and the S oblique. The bay count is not verified (no head-on view at countable resolution). |
| E court and N face | 3 | Assumed from rules, as NOTES says. The NE oblique shows the same dense regular rhythm on the spine E face and both wing court faces, so nothing contradicts the model, but nothing confirms the counts. |
| Roofs | 3 | Dark membrane, light coping on the whole parapet, the roof step between `M_Body_W` and `M_Body_E` per the lidar: good. But four rooftop objects have the wrong finish (defect 2): the obliques show `M_PH_SouthMid` as a long light-grey louvred unit and `M_PH_SouthW` as a white box (both brick here, and `SouthMid` even has a roof door), and the tops of `M_PH_North` and `M_PH_Annex` are light-grey units sitting on brick bases. The 2024 solar array is absent from the lidar and from all the Google imagery, so leaving it out is right. |
| Entrances & street | 4 | Main entrance: landing at 14.30, 4 risers of 0.15–0.16 m on axis and 1.5–1.8 m off axis, the player stops at the door glass (ray hit u −312.36), no rail in the way, and the court walk from Ruskin Ave rises at most 0.06 m per 0.25 m. Annex door: landing 11.96, a single riser of 0.14–0.18 m, stops at the door / architrave. Service opening at grade. Misses: the main-entrance lanterns are buried inside the porch (defect 3), and a stone ledge runs across the service opening (defect 5). |
| Ground contact | 5 | Every skin runs 0.3–0.9 m under the DEM. No glass face sits below grade (audit BURIED: none). Detail starts at or above the door sills. |
| Model quality (web) | 4 | 27,312 / 60k tris, 7 shared materials, `MAT_GlassDark` the only glass, all 17 massing volumes closed with positive volume, no degenerate faces. SHADOW 372 / 3,000, COLLIDER 11,808 / 16,000. The coplanar pairs are mostly hidden (massing bottoms at 10.41, penthouse bottoms on the parapet plane, cornice soffit squares at the outer corners). One visible kind: collinear wall joints where both skins run OFF past the joint (defect 6). |
| Signage | 5 | No lettering on any face in SV. The small blue plaque beside the annex door is a plain panel with no text, which is right. The Pitt post sign on the W court lawn is landscape. |

## Lidar metrics (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.8797 | ≥ 0.97 ✘ (waived; gate passes with `--accept-iou`) |
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.19 m | ≤ 1.0 ✔ |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 292 | all outside the walls (see the scorecard; 0 inside the footprint) |

The worst roof cells (annex N edge, e.g. (−595, 247): lidar 41.85 against model 41.26) are parapet-edge cells, where
the 1 m DSM max picks up the 41.93 coping. They do not need a fix.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The spine W face (main entrance) has the wrong column layout, hoods and porch width.**
- **Where:** `facades.py`, "main entrance" block: `PB_HW = 3.20`, `SPINE_COLS = [sv_e − 5.8, sv_e − 2.6, sv_e,
  sv_e + 2.6, sv_e + 5.8]` (centre column `pair` on floors 2–8), triangular pediments on `sv_e ± 2.6`, arched windows
  only at `sv_e ± 5.8`. Spine W face u −312.3, v 586.8…605.95, axis v 596.375 (world (−637.83, 216.13)).
  Objects `F_BodyW_W*_skin` (the spine face), `F_BodyW_W*_detail`.
- **Evidence:** SV Aug 2021 (pano `FgaDyBo2…`, heading 52, near head-on, zoomed). Scaled on the spine face
  (19.15 m), about 40 px/m:
  - The porch is about 5.1 m wide (half width ≈ 2.55), not 6.4 m.
  - On the 2nd floor, two single windows stand right over the porch at about ±1.1 m, each under a curved, carved stone
    hood (segmental / cartouche, not a triangular pediment). Floors 3–8 keep two singles at the same ±1.1 m. There is no
    centre window or pair on the axis.
  - Three-light windows (≈2.5 m wide, white sashes, balustrade panels under them on the base cornice) at about
    ±4.0 m, on every floor.
  - Further out, singles at about +6.8 and +8.6 m (seen on the S half; mirror them N).
  - Ground floor: round-arched windows at about +4.0 and +7.8 m, with a square louvre vent between them at about
    +5.7 m, sill level with the other arches. On the N half the matching openings are hidden by a tree; mirror them.
  - The two wall lights are on the porch face either side of the door, at about door-head height.
- **Fix:**
  - `PB_HW = 2.55`; the landing and steps stay centred (landing ±2.2 still fits).
  - Replace `SPINE_COLS` with singles at `sv_e ± 1.1`, a new `KIND["triple"] = (2.50, 3, 0.12)` at `sv_e ± 4.0`, and
    singles at `sv_e ± 6.8`, `sv_e ± 8.6`. Check `W.fits` at the inner corners (8.6 + 0.48 < 9.575).
  - Drop the triangular pediments. Put a segmental hood on the two `± 1.1` 2nd-floor windows: a 1.3 m stone slab
    plus a 6-segment arc (rise ≈ 0.35 m) in `MAT_Limestone`, 0.14 m proud.
  - Ground floor: `arch_window` at `sv_e ± 4.0` and `sv_e ± 7.8`, and a 0.7 × 0.6 m `MAT_DarkBronze` louvre at
    `sv_e ± 5.7`, 16.3–16.9.
  - The 2nd-floor balustrade panels follow the new columns (triples on the base cornice, none over the porch).
  - Expected tris: about the same (the pair column goes, the triples add 1 sash each).

**2. Four rooftop objects have the wrong finish.**
- **Where:** `facades.py`, `UNITS` set (metal skin) and the roof-door loop. Objects `F_PH_SouthMid_*_skin`
  (u −304.2…−300.55, v 576.8…584.3, top 44.13), `F_PH_SouthW_*_skin` (u −309.85…−306.45, v 581.1…584.35, top 43.73),
  `F_PH_North_*_skin` (u −309.9…−306.5, v 608.2…611.45, top 46.39), `F_PH_Annex_*_skin` (s −483.95…−480.9,
  t 419.35…422.4, top 46.39).
- **Evidence:** in the S, SW and NE obliques (zoomed on the roof):
  - The long object on the S wing next to the spine is a light-grey louvred mechanical unit with a shallow ridged top.
  - The box W of it is white or light grey.
  - The N-wing penthouse and the annex penthouse are brick boxes with a light-grey unit standing on top. The upper
    stage is light, not brick.
  - `M_PH_Spine` and `M_PH_Notch` are brick boxes with dark tops, as modelled. `SpineUnit`, `NorthUnit*` and
    `SouthVent*` are light units, as modelled.
- **Fix:** add `M_PH_SouthMid`, `M_PH_SouthW`, `M_PH_North` and `M_PH_Annex` to `UNITS` (skin in `MAT_MetalPanel`).
  Their bases `M_PH_NorthBase` and `M_PH_AnnexBase` stay brick. Remove `PH_SouthMid` (and, by the same rule,
  `PH_North` / `PH_Annex`, which now are units) from the roof-door list, so the steel doors land only on `PH_Spine`,
  `PH_Notch` and the brick bases. Optionally, give the units a light top: put `MAT_MetalPanel` on the top face of
  these 4 massing boxes. No lidar change.

### LOW

**3. The main-entrance lanterns are buried inside the porch.**
- **Where:** `lantern(W, x, 16.20)` for `x in (sv_e − 2.55, sv_e + 2.55)`. The porch spans `sv_e ± 3.20` to
  w = 0.55, and the lantern box sits at w 0.27–0.53, so it is fully inside the porch volume. `main_ent.png` shows no
  lanterns.
- **Fix:** mount them on the porch face: a `lantern()` variant with the wall offset `OFF + PB_D` at `sv_e ± 1.45`,
  z ≈ 16.6 (door head 17.35, as in SV), or at `sv_e ± (PB_HW + 0.35)` on the wall, outside the porch, if defect 1
  is fixed first.

**4. The annex ground-row windows sit too low.**
- **Where:** annex front (`AXF`, `F_BodyE_E2_*`), `window(W, x, "single", R_BASE, …)` with `R_BASE = (12.35, 13.75)`.
  The sidewalk there is 11.8–11.9 and the door runs 11.96–14.41.
- **Evidence:** SV Nov 2024 (pano `VZWhgMY2…`, heading 275, zoomed): the ground-row window heads line up with the
  door head, and their sills are about 1 m above the sidewalk. In `annex_door.png` the window heads are 0.66 m
  below the door head.
- **Fix:** on the annex front only, use the row `(12.90, 14.40)` (same width). That keeps 0.55 m of stone under the
  1st-floor sill at 14.95. Also centre the door on column 4 (`sd = AX_COLS[3]`, t ≈ 421.6 instead of 421.0), because
  SV shows the door right under that column's windows. Move the landing, lantern and plaque with it.

**5. A stone ledge runs across the service opening.**
- **Where:** the water-table cap `W.mb.box(a + 0.3, b − 0.3, OFF, OFF + 0.05, W.plinth − 0.12, W.plinth, …)` on
  `F_BodyE_S0_skin` runs unbroken across the two 2.5 m service bays at u −274.6 / −271.6 (world ≈ (−591.6, 225.2)).
  The collider walk reads a 0.18 m lip (11.96 over grade 11.78) in front of the opening.
- **Fix:** split the cap at the holes (`for` each run between `W.holes` whose bottom is below the plinth), or skip the
  cap over `sv ± 1.4` of the two service bays.

**6. Collinear skins overlap at the wall joints.**
- **Where:** where two volumes' walls continue on one line, both skins are extended by `OFF` (and the cornice by
  `OFF + 0.45`) past the shared vertex:
  - `F_BodyW_S0_skin` / `F_BodyE_S0_skin` at u −297.25 on the S face (world ≈ (−627.5, 207.0)). Audit: brick/brick
    5.91 × 0.10 m, limestone/limestone and limestone/brick strips. The two walls' plinths differ, so a 0.1–0.2 m
    stripe can flicker between stone and brick at the water table.
  - `F_BodyE_N5_skin` / `F_Lightwell_N2_skin` at u −292.75, v 587.22 (E court).
- **Fix:** in `build_skin`, extend a segment end by `OFF` only when the neighbouring wall turns (the dot product of
  the two wall directions < 0.99). Do the same for the cornice `± 0.45` extension, and give both walls of a collinear
  joint the lower plinth.

**7. The W court basement grilles are flat panels; the real ones are railings around light wells.**
- **Where:** `arch_window(..., grille=True)` draws `MAT_DarkBronze` rects at w OFF + 0.015 under the arched windows
  of the W faces.
- **Evidence:** SV (Ruskin Ave) shows black iron railings, about 0.8 m tall, standing at grade about 0.3–0.5 m out
  from the wall in front of the basement windows, on the wing W ends and in the court.
- **Fix (optional):** replace the flat panel with a dark basement window (glass at G_W) plus a 3-bar railing
  (posts every 0.15 m) 0.45 m out, from grade to grade + 0.8, in `_WINDOW_DETAIL` (`cm_collide = 0`, so walks are
  not blocked).

### Noted, not defects
- The temporary event tent over the main steps (SV Aug 2021) is rightly not modelled.
- The 2024 solar array is not in the lidar (Apr–May 2024) or in any of the Google imagery, so its layout is unknown.
- The white modular trailer and the low dark-roofed shed in the Music lot SE of the S wing are separate buildings.
- The court walk with its outer steps and the two short lamp posts, the lawns, the planting beds on N Bellefield and
  the Pitt post sign are landscape (NOTES hand-off).
- The roof seam between 41.44 (`M_Body_W`) and 41.26 (`M_Body_E`) is lidar-backed (two membranes); keep it.
- Some glass panes render white in WORKBENCH (studio specular on the 0.3-metallic `MAT_GlassDark`). This is a render
  artefact, not a model fault.
- The SW-corner stone base stops at the corner (`sw_corner.png`). Whether the W-face limestone wraps onto the S face
  could not be resolved in the imagery. Leave it as it is.

## Fixes after review

All the fixes are in `src/facades.py`. It is still re-runnable: it re-executes `massing.py` and rebuilds everything
except the massing. The pre-fix script is kept as `src/facades_prefix.py.bak`.

1. **Main entrance face (medium):** the porch half width is now 2.55 m (5.1 m wide). The new columns are singles at
   sv_e ±1.1, a new `KIND["triple"] = (2.50, 3, 0.12)` at ±4.0, and singles at ±6.8 and ±8.6, on every upper row and the
   attic. The ground floor has round-arched windows at ±4.0 and ±7.8 and a 0.7 × 0.6 bronze louvre with 5 slats at ±5.7
   (z 16.30–16.90). The pediments are replaced by segmental stone hoods (1.3 m wide, 0.35 m rise) over the two ±1.1
   2nd-floor windows. Balustrade panels follow the new columns, except under the porch balcony.
2. **Rooftop finishes (medium):** M_PH_SouthMid, M_PH_SouthW, M_PH_North and M_PH_Annex are now in `UNITS`. Their skins
   are `MAT_MetalPanel`, and the top faces of their massing boxes are `MAT_MetalPanel` too. NorthBase and AnnexBase stay
   brick. The roof-door list is now only PH_Spine and PH_Notch.
3. **Lanterns (low):** they moved from inside the porch to the wall just outside the porch returns, at sv_e ±2.90,
   z 16.40.
4. **Annex front (low):** the ground row is now (12.90, 14.40) on the annex front only. The window heads line up with
   the door head (14.39). The door is centred on column 4 (`sd = AX_COLS[3]`, t ≈ 421.64), and the landing, lantern and
   plaque moved with it. The door cornice is lowered to zd+2.58..zd+2.86 so it stays under the 1st-floor sill.
5. **Service opening lip (low):** the water-table cap is now split around any opening that crosses its band, with
   0.15 m clear on each side. The collider walk on the service line is now flat (no 0.18 m lip).
6. **Collinear joints (low):** `_continues()` finds walls that continue on the same line (BodyW_S0/BodyE_S0 and
   BodyE_N5/Lightwell_N2). At those ends the skin, cornice, base cornice, water table and coping stop at the shared vertex
   instead of extending OFF / OFF+0.45. Both walls take the lower plinth (11.96 and 13.55). In the audit the S-face
   overlap on the wall plane is gone (`renders/review/audit_after_fix.txt`).
7. **Basement grilles (low, optional, done):** the flat panels are replaced by a dark basement window (a real hole with
   glass and a bronze bar) and a 3-rail black iron railing. The railing stands 0.45 m out from the wall, runs from grade
   to grade + 0.8 with posts every ~0.15 m, and has side returns to the wall. It is detail only (`cm_collide = 0`). It is
   skipped wherever another opening is below the arch.

Checks after the fixes:
- `hero.mjs verify`, with the same tree waiver: roof median 0.04 m, p95 0.19 m, IoU tolerant 0.879 (was 0.880; the
  narrower porch), lidar-only 294, model-only 0. ok.
- `hero.mjs stats`: 31,330 triangles, shadow 372, collider 14,331 (budget 16k, no collapse). ok.
- Collider walk: `renders/review/collider_walk_fix.py` → `collider_walk_after_fix.txt`. The main-entrance profile is
  unchanged (4 steps to 14.30, stops at the door). The annex door at the new t has one 0.15 m step onto the 11.94
  landing. The service line has no lip.
- Renders in `renders/fix/` (`main_ent`, `annex_door`, `roof`, `service`, `w_court`).
