# 5218 Forbes Ave (5218-5220 duplex): independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model, and I changed nothing in it. The .blend was never saved: every
probe and render ran from scripts in Blender `-b` with no `save_mainfile`. Scripts, all in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan and lidar-only classification. It is
  adapted from the beeler_5126 review. Output goes to `audit.txt` and `lidar_only.json`.
- `probe.py`: exact face listings for the stair sides, the thresholds and the 5220 door.
- `multi.py`: the renders.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `forbes_5218`), and each slot was
released.

Frame: grid G from NOTES.md, with origin (672.438, -317.176) and rotation -60.9°. +u = SE (NW wall 0.20 → SE wall 7.45),
+v = NE toward Forbes Ave (rear 1.35 → front 14.30), and `h = Z - 20.45`. Model: `FORBES_5218` in `blender/forbes_5218.blend`,
built by `src/massing.py` + `src/facades.py`. It has 30 mesh objects, 5,839 tris, 8 materials and `SIGN_1` / `SIGN_2`.

Evidence used:
- `hero.mjs verify forbes_5218` and `hero.mjs stats forbes_5218`, both re-run. The numbers match NOTES.md exactly.
- Raw lidar (`src/_pts.npy`) around the rear porch, the stair landing and the yard NW of it. DEM samples along the
  front approach, at the rear door and at the NW side door.
- WORKBENCH renders in `renders/review/`, with REF hidden except the terrain:
  - `top`;
  - 8 obliques `obl000` to `obl315` (30 m out, 47 m up; the number is the world heading the camera looks toward);
  - eye level: `front` (at the facade pass's head-on pano spot), `front_nw`, `front_se`, `porch`, `porch_close`,
    `stair_se`, `se_side`, `nw_side`, `rear`, `rear_se`, `rear_nw` and `rear_close`.
- Google Street View, Nov 2024. Viewed only: nothing was saved or traced.
  - Pano `8mIFbtbK5kZGCuzsFVlYpA`, head-on from Forbes, at headings 236–238 and pitches 12 / 14 / 30.
  - Pano `QoQoPqR4WdwwGQJJHDn2sA` (5221 Forbes), headings 262 / 264. I fitted my own pinhole: two points on the
    SE-wall plane, checked against the front-face bays (brick-strip window predicted at px 778–859, seen at 775–840;
    porch SE end predicted at 874, boards start at 865).
  - Pano `Kvb2eamxpuOesZNKtoicgg` (5219 Forbes), heading 205.
- Google Maps 3D. Viewed only.
  - Top-down: roof, both dormers, porch, chimney, and the parking pad where the garage was.
  - Oblique from Forbes, heading 241.
  - Oblique from the back yard, heading 61: rear dormer, roof deck and its railing, the two-storey rear porch.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Walls:** NOTES.md places them on the wall-return lines (u 0.20 / 7.45, v 1.35 / 14.30). **Eaves and rakes:** the 0.55–0.65 m boxed overhangs are measured on all four sides. **Roof planes:** fitted with a 0.035 m median residual. **Verify:** roof residual median 0.135 m and p95 0.27 m, both within target, with bias -0.131 (the max-of-cell DSM on 32° slopes). 0 model-only cells. **Street View:** in my own SE pano fit the SE-wall front window falls at v 10.96–11.66 (model 11.38–12.18). The meter and corner downspout are at v 13.76 (model 13.73). |
| Massing | 5 | **Roof:** side gable with the ridge parallel to Forbes. **Dormers:** a wide white shed dormer on each slope. **Porch:** a two-storey front porch over u 0.20–5.55 with a shed roof under the main fascia. **Rear:** a two-storey rear porch carrying a railed roof deck, and an outside stair. **Chimneys:** a tall SE chimney near the front, and a small NW one behind the ridge. Google 3D top-down and both obliques agree. Street View at pitch 30 shows the chimney at the SE end of the front slope, just outside the dormer's SE cheek, rising well above the dormer roof, as modelled. **Garage:** way/544173882 is a parking pad with a car in Google 3D, and the 2024 lidar sees nothing there. Leaving it unmodelled is right. |
| NE (front) elevation | 4 | Matches the head-on pano:<br>- the SE brick strip with one window per floor;<br>- under the porch: window, the 5220 door behind a black iron security gate, lamp and mailbox, then the 5218 door with a glass upper panel;<br>- the "5220" / "5218" numerals painted vertically on the middle and NW lower posts;<br>- the slatted lower rail, the dark board parapet on the upper porch, open above it with two windows behind;<br>- the dark header with rafter tails, and the white dormer with a centred window pair under the white main fascia.<br>Two misses: the porch ends are open in the model but boarded full height in reality (defect 1), and the front downspout is at the wrong end of the brick strip (defect 4). |
| SE / NW side elevations | 4 | **SE:** 5 + 5 windows and an attic window, a tall rusticated stone base at the front corner, the meter, and the corner downspout. All confirmed. **NW:** the upper windows and two attic windows are confirmed. The ground floor is behind a conifer (ASSUMED), and so is the basement-level white side door with its stoop. Both side views also show the porch end walls (defect 1). |
| SW (rear) elevation | 3 | Never visible at eye level (yard trees). The volumes come from the lidar and Google 3D agrees with them: the deck at 6.71 with a railing to 7.56, the upper porch floor at 3.86, the landing at 3.3, and the three posts. The openings, the stair direction (NW) and the porch details are ASSUMED. The lidar has no returns between u -1.0 and 1.8 on the landing line, which is consistent with a stair falling NW but does not prove it. |
| Roofs | 4 | Brown shingle main slopes and dormer roofs, white boxed fascias and rakes, a dark membrane on the porch roof and the deck, K-gutters, and chimney caps. Street View shows the SE chimney top plain, with no flue tile visible. The model's flues reach Z 31.99 against a DSM maximum of 31.62 (defect 6, nit). Google 3D reads the roof tan. Street View reads it brown. The model's brown is right. |
| Ground contact | 4 | **Buried:** the BURIED list is empty, and every skin and massing base sits 0.5–2.3 m below grade. **Front:** the doors stand on the porch floor (21.45). The front stair has 11 risers of 0.182 down to the concrete landing at h -1.00. **Rear:** the posts reach below grade. **Front approach:** the landing's front edge stands 0.29–0.43 m above the DEM, against a player step of 0.36. Nothing covers the 2.3 m climb from the landing down to the sidewalk: no hero part and no landscape area (`forbes_corridor` stops short of this lot) (defect 2). |
| Model quality (web) | 4 | **Budgets:** 5,839 / 60k tris and 8 / 8 materials, so there is no material headroom. Glass is `MAT_GlassDark`, double-sided. Every opaque material is back-face culled. SHADOW is 140 / 3,000 and COLLIDER 3,813 / 16,000. **Geometry:** all 10 massing volumes are closed (0 non-manifold edges, positive volume), and there are no degenerate faces. **Collision flags:** detail and sign objects have `cm_collide = 0`. **Defects:** two real threshold z-fights (defect 3). **Audit false positives** (checked with `probe.py`):<br>- the F_Porch concrete / white pair at u 2.85: the tread sides are at 2.85 and the skirt at 2.88;<br>- the 5220 door glass: 5 mm in front of the leaf, intentionally;<br>- `M_Main` / `M_Chimney_NW`: same material, behind the skin. |
| Signs | 5 | `SIGN_1` text `5\n2\n2\n0` (middle post) and `SIGN_2` `5\n2\n1\n8` (NW corner post). Both are 12-tri box panels on the post fronts at h 1.85–2.75, where the head-on pano shows the painted numerals, with `cm_collide = 0`. No `data/signs.json` style. The default light text suits the light paint on the dark posts. |

## Lidar metrics

`hero.mjs verify forbes_5218` (re-run 2026-12-11; identical to the massing and facade passes):

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.135 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.27 m | ≤ 1.0 ✔ |
| roof_bias_median | -0.131 m | |
| iou_lidar (raw) | 0.3994 | |
| iou_lidar_tolerant | **0.5364** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.6643 | |
| cells lidar-only > 1 m | 159 | see below |
| cells model-only > 1 m | 0 | 0 ✔ |
| model_max_z / dsm_max | 31.99 / 31.62 | chimney flues (defect 6) |

My classification of the 159 lidar-only cells (`renders/review/lidar_only.json`): all are in the 6 m ring and none is
inside the OSM outline.

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 59 | yard trees SE and S, and the street / front-yard trees |
| inside neighbour OSM outlines | 53 | 27 on 5216 (way/544174416), 26 on the SE neighbour (way/544174046) |
| solid > 4 m | 24 | 5216's side roofs past its OSM ring (u -3.7 to -4.2, 6–7.6 m); the SE neighbour's eave past its ring (u 9.7–10.1, 6.6–9.8 m); tree crowns behind the SE neighbour (u 9–12, v -3..1, up to 13.3 m); front-yard crowns at v 17.6–20.7 (4.4–5.0 m, well above the 1 m stair rails) |
| low (< 4 m) | 11 | the front hedges and the low crown before the porch; the shrub mass NW of the rear stair (u -2..0.3, v -4.5..-2.6, 2.6–3.5 m with 1.1 m spread; not a structure: no returns on the stair line) |
| DSM only | 12 | interpolation at the neighbours' eaves / vegetation |

None of these cells is 5218 structure. **The waiver reason in NOTES.md is fair**, and my totals give the same
conclusion. Suggested reason: "Tolerant IoU 0.54: none of the 159 lidar-only cells is this house: 59 tree crowns, 53
inside the neighbours 5216 (way/544174416) and way/544174046, 24 their roof edges past OSM or crowns, 11 front/back-yard
hedges and shrubs, 12 DSM-only; 0 model-only cells; roof residual median 0.135 m".

## Prioritized defects

No HIGH defects. The volumes, the levels, the bays seen in Street View and every budget are right.

### MEDIUM

**1. The porch end walls are boarded full height on both levels, but the model has open ends.**
- **Where:** `F_Porch` / `F_Porch_detail` (`FORBES_5218_PORCH`, `_TRIM_DETAIL`), the ends at u 0.20 (NW, `PU0`) and
  u 5.55 (SE, `PU1`), from v 14.36 to 16.70. Today these carry the 1.0 m upper parapet (`rail_box` + `slats` at
  `PU0 + 0.03` / `PU1 - 0.03`) and the 0.95 m lower slatted rail. World: NW end (685.1, -310.4) to (687.1, -309.2);
  SE end (687.7, -315.0) to (689.7, -313.9).
- **Evidence:**
  - From 5221 (SE), the porch's SE end is one wall of dark vertical boards. It runs from the brick porch base up to
    the porch-roof header, through both levels. Street View starts it at px 865, against 874 predicted for u 5.55 by
    my fit.
  - From 5219 (NW), the NW end is the same: dark vertical boards from the base to the porch roof.
  - Only the front (NE) side is open: the parapet above, the slatted rail below, and the stair opening.
- **Effect:** from either end of the Forbes sidewalk the porch reads as an open frame, but the real one reads as a
  dark boxed bay. It also changes collision: players can currently walk in and out through the ends.
- **Fix:** in `facades.py`, replace the two end runs of the upper parapet and of the lower rail with full-height board
  walls at u `PU0 + 0.03` and `PU1 - 0.03`, from v `VS + 0.02` to `PV1 - 0.06`:
  - each wall is one `MAT_TrimDark` panel box (0.03 m thick, in `por` so it collides);
  - it runs from `zf` (h 1.00) to the porch-roof underside (`porch_h(u, v) - 0.25`; it slopes, so build it as a
    trapezoid or step it);
  - put vertical batten slats (0.14 / 0.04 gap) in `por_d` on its outer face;
  - leave the upper-floor slab edge band and the header as they are.

  Keep the front parapet and the front rail. Tris go up by about 1–2k, well within budget.

**2. The front approach ends at a 0.3–0.4 m lip, and nothing models the 2.3 m climb to the sidewalk.**
- **Where:**
  - The concrete landing box in `F_Porch`, at u 0.85–3.15, v 19.30–20.40, top h -1.00 (Z 19.45). World front edge
    centre (691.2, -309.0).
  - The DEM along u 2.0: v 20.4 → h -1.39, 21 → -1.70, 22 → -2.32, 23 → -2.94, 25 → -3.66 (sidewalk).
- **Evidence:**
  - The head-on pano shows concrete steps with a pipe handrail. They climb straight from the sidewalk through the
    clipped hedges to the foot of the wooden stair, and they are on this lot.
  - NOTES.md left them to landscaping, but no landscape area covers the lot: `forbes_corridor`'s boundary excludes
    both (691.2, -309.0) and (695.3, -306.8).
  - The landing lip is 0.29 m at u 3.15 and 0.43 m at u 0.85. The player's climbable step is 0.36 m
    (`src/player/motor.ts` STEP).
- **Effect:**
  - In the sim the main entrance is reached up a 27° grass slope.
  - Then comes a lip that blocks walking over most of the landing width.
  - The approach is also the most visible part of the site from Forbes.
- **Fix:** in `facades.py` (a new block after the front stair, in `por` so it collides), model the concrete
  front-yard steps:
  - about 13 risers of about 0.18 m;
  - from the landing at v 20.40 (h -1.00) down to the sidewalk edge at about v 24.6 (h -3.6);
  - the same width as the landing (u 1.15–2.85, the head-on pano puts them in line with the wooden stair);
  - each tread box reaching down to `gz - 0.3`;
  - a dark pipe handrail on the NW side (`bar` in `por_d`; MAT_TrimDark is fine).

  If the steps don't fit, at least add one 0.2 m riser in front of the landing (v 20.40–20.70, top h -1.20), so that
  the lip is under 0.36 everywhere. In the manifest note, say that the front-yard steps belong to the hero.

### LOW

**3. Both upper-porch door thresholds are coplanar with the porch-floor membrane.**
- **Where:**
  - Front: `F_Front_skin` has a `MAT_Concrete` +Z face at Z 24.230 (u 0.83–1.73, v 14.30–14.41). It lies on the
    `M_PorchFloor` `MAT_RoofMembraneDark` top at 24.230. World about (685.6, -311.3, 24.23).
  - Rear: `F_Rear_skin` has a concrete face at Z 24.310 (u 2.15–3.05, v 1.24–1.35), on the `M_RearPorchFloor` top
    at 24.310. World about (674.8, -318.8, 24.31).
- **Effect:** a 0.9 × 0.1 m strip flickers between grey and black at each upper door. It shows from the porch, from
  the deck and from above.
- **Fix:** `door()` builds the threshold box from `za - 0.05` to `za`. Raise it to `za + 0.01` (top 1 cm over the
  floor) when the door stands on a slab, i.e. both `P_UP` / `R_UP` doors. Or drop the box there, because the slab
  already closes the opening.

**4. The front-face downspout is at the SE corner, but the real one is beside the porch.**
- **Where:** `downspout(w, 0.12, …)` in `facade_front()`, at u 7.33 on the front face (`F_Front_detail`). Together with
  the SE-wall corner downspout in `se_extra`, this puts two white pipes 0.1 m apart at the SE front corner (see
  `renders/review/se_side.png`).
- **Evidence:**
  - Head-on pano: one white pipe runs full height between the brick-strip windows and the porch, at about u 5.6.
  - SE pano: a pipe at px 855, between the brick-strip window (775–840) and the porch end (865).
  - The SE-wall pipe near the corner, with the meter at its foot, is right.
- **Fix:** move the front downspout to `S(5.62)`, between the window frame at 5.71 and the porch end at 5.55, and
  check that it clears the window frame.

**5. The front stair rails are weathered natural wood with balusters, not white.**
- **Where:** the skirt boards, handrails, balusters and newels of the front stair in `F_Porch` / `F_Porch_detail`
  (`MAT_TrimWhite`).
- **Evidence:** the SE and NW panos show light tan-grey bare wood rails and balusters on both sides, with a wide flat
  cap board. The treads are grey and peeling.
- **Fix:** optional. There is no free material slot (8 / 8). Keep `MAT_TrimWhite`, or use `MAT_Concrete` (a closer
  grey) for the rails only. A wider flat top rail (0.12 × 0.04 box instead of the 0.03 bar) would read better.

**6. The chimney flue tiles may not exist.**
- **Where:** the flue boxes on both chimney caps (`F_Roofs` / `F_Roof_detail`), which reach Z 31.99.
- **Evidence:**
  - Street View at pitch 30 shows the SE chimney top plain.
  - The DSM maximum in the footprint is 31.62.
  - The NW chimney's highest return is h 11.38 (Z 31.83).
- **Fix:** optional. Drop the flue tiles, or cut them to 0.15 m, so that `model_max_z` comes within about 0.2 m of
  the lidar.

**7. The rear and NW ground floor are assumed, and the rear door sits 0.21 m above the front floor.**
- **Where:** `F_Rear_skin` / `F_Rear_detail` (all openings), the `F_RearPorch` stair direction, and the NW
  ground-floor windows.
- **Detail:** the rear door sill is 21.66 (`max(FL1, gz + 0.1)`), against the 21.45 ground floor at the front, and
  0.23–0.33 m above the yard with no step.
- **Fix:** none required. State it in the manifest `note` ("rear openings and rear stair direction assumed; rear hidden
  by trees"). Optionally add a 1-riser concrete stoop at the rear door.

**8. Same-material coplanar faces and small touches (nit).**
- **Where:**
  - the `M_Main` / `M_Chimney_NW` brick at u 0.20 (behind the NW skin, not visible);
  - the ground-floor door thresholds at Z 21.45 on the porch-floor cap (concrete on concrete);
  - the `F_Porch_detail` / `F_Porch` dark header pieces at Z 25.6;
  - the `F_RearPorch_detail` / `F_RearPorch` dark post and rail at (1.96, -0.99);
  - a 0.03 × 0.1 m NW attic-frame / reveal touch at Z 28.87.
- **Fix:** none needed.

**9. Site items (integration and landscape, not this hero):**
- **Garage:** hide way/544173882 in the manifest (`--hide way/544173882`). It is gone: the lidar sees nothing there,
  and Google 3D shows a parking pad with a car.
- **Trees:** run `tree_hero_clash.py --hero forbes_5218` at integration. The front-yard tree right before the porch
  (crown cells 4.4–5.0 m at u 4–5, v 18.7–20.1) and the yard trees SE and S of the rear porch are real trees: shrink
  `r` where a crown enters a wall rather than removing them.
- **Hedges:** the clipped hedges either side of the front steps are landscaping.

## Notes for the export lane

- **Verify gate:** run `hero.mjs verify forbes_5218 --accept-iou "<reason>"` with the reason above or the NOTES.md one.
  Every other target is met.
- **Fix order:**
  1. Defect 1 (porch end walls) and defect 2 (front-yard steps, or at least the extra riser), both in `facades.py`.
  2. Then 3 and 4, which take minutes.
  3. 5 and 6 only if time allows.

  None of them touches `massing.py`, so the shadow proxy is unchanged. The collider gains the end walls and the steps.
- **After the fixes**, re-run in order:
  1. `facades.py` (it re-execs the massing);
  2. `verify --accept-iou …`, `stats`, `export`, `pack`;
  3. `renders/review/audit.py`.

  BURIED must stay empty, and the COPLANAR list must no longer have the 24.23 / 24.31 threshold lines.
- **Budgets:** 5.8k / 60k tris, collider 3.8k / 16k, but **materials are at 8 / 8**. Do not add one.
- **Manifest:** name "5218 Forbes Avenue", `cmu: true`, `--hide way/544173882`. Add a note that it is the 5218-5220 duplex
  and which parts are assumed (the rear and the NW ground floor). `sources`: USGS 3DEP lidar. Google imagery is
  reference only and is not listed.
- **Viewpoints:** the head-on spot across Forbes (G u 3.0 / v 30.7), plus one from each end of the sidewalk (G u -12 / v
  26 and u 18 / v 27). Those show the porch end walls from defect 1.

## Fixes after review (export pass, 2026-12-11)

All the changes are in `src/facades.py` and can be re-run. `massing.py` is unchanged, so the shadow proxy is unchanged
(140 tris). The pre-fix script is in `src/facades_preexport.py.bak`.

| # | Defect | Fix |
|---|---|---|
| 1 (medium) | Porch ends open | The end runs of the upper parapet and the lower rail are gone. Each end now has a full-height `MAT_TrimDark` board wall in `F_Porch` (collides): a 0.03 m panel at PU0 + 0.03 / PU1 - 0.03, from v 14.38 to 16.64, rising from the porch floor (Z 21.45) to the sloped porch-roof underside (porch_h - 0.25). On its outer face are 12 boards, 0.14 m wide with 0.04 m grooves, in `F_Porch_detail`. The front parapet now runs on to meet the end walls (PU0 + 0.045 .. PU1 - 0.045). The front lower rail is unchanged. |
| 2 (medium) | Ledge at the stair foot, no front-yard steps | New front-yard concrete steps in `F_Porch` (collides): 14 equal risers of 0.189 m with 0.35 m treads, from the landing (h -1.00, v 20.40) down to the sidewalk (h -3.64, v 25.30), u 1.15-2.85. Each tread block reaches 0.3 m below the lower of the tread top and the DEM. A dark pipe handrail (three posts and a rail at 0.92 m) runs on the NW side at u 1.05 (`F_Porch_detail`). `src/steps_probe.py` has the DEM profile. |
| 3 (low) | Thresholds z-fighting on the porch slabs | `door(..., thr=0.01)` lifts the threshold 1 cm above the sill for the two upper-porch doors (front P_UP, rear R_UP) and for the two ground-floor front doors on the porch cap. The 24.23 / 24.31 COPLANAR lines and the 21.45 one are gone from `renders/review/audit_after_fix.txt`. |
| 4 (low) | Front downspout at the SE corner beside the SE-wall pipe | Moved to u 5.61, between the SE brick-strip windows and the porch end. It clears the sill (u 5.66) and the end-wall boards (u 5.555). |
| 5 (low) | White front-stair rails | No material slot is free, so the rails, balusters, skirts and newels use the closest grey, `MAT_Concrete`. The top rail is now a flat 0.12 × 0.04 m cap rail. |
| 6 (low) | Chimney flue tiles above the lidar | Removed. `model_max_z` is now 31.81 (was 31.99); the lidar max is 31.62, with an NW chimney return at 31.83. |
| 7 (low) | Rear door 0.23-0.33 m above the yard | A one-riser concrete stoop (ASSUMED), u 2.05-3.15, 0.8 m deep, top h 1.05: 0.12 m above the yard and 0.16 m below the sill (1.21). The rear and NW ground-floor guesses are listed in the manifest note. |
| 8 (nit) | — | No change. |
| 9 (site) | Garage, trees, hedges | The manifest has `--hide way/544173882`. The tree clash and the hedges are left for the integration and landscape steps. |

Audit after the fixes (`renders/review/audit_after_fix.txt`):
- BURIED is empty.
- The new COPLANAR lines are false positives. The audit tests planes to 5 mm using float32 polygon normals at
  coordinates around 700 m, and on faces only 3-14 cm wide that test is not reliable. The face vertices put the pairs
  2-6 cm apart: the end-wall boards are 2 cm in front of the panel, the panel's front edge is 6 cm behind the
  porch-slab face, and the downspout is 1 cm off the boards. `src/coplanar_probe*.py` checks this.

Renders (WORKBENCH, `renders/fix/`): front, front_nw, front_se, porch, stair_se, rear_close. From both ends of the
sidewalk the porch ends now read as closed board walls, and the steps run down to the sidewalk.

Results after the fixes:
- **verify** (with `--accept-iou`, using the reason from this review): tolerant IoU 0.5364 (waived), roof median
  0.135 m, p95 0.27 m, model-only cells 0, ok.
- **stats**: 5,603 tris, 8 materials, shadow 140, collider 3,535 / 16k (render minus relief; not collapsed).
- **pack**: `public/models/forbes_5218.glb`, 187.2 kB, 8 primitives, 5,579 tris, ok.
