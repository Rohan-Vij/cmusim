# 418 South Craig Street (Subway), `craig_418`: independent review

Review pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
probe and render ran in Blender `-b` from scripts with no `save_mainfile`. Scripts and output are in `renders/review/`:
- `audit.py` → `audit.txt`: per-object bounds in grid G, materials, massing closure and volume, coplanar same-facing
  overlaps (inside the model, and against craig_414 appended in memory from `blender/craig_414.blend`), `REF_terrain`
  along the front / recesses / rear, the recess-floor top against the terrain, the roof curb heights against the
  membrane, top-of-everything probes at the piers, glass and material settings.
- `multi.py` (WORKBENCH, back-face culling on, REF hidden except the terrain): `top`, `obl000`–`obl315` (0 = from the
  north), `st_front`, `st_se`, `st_ne`, `door_subway`, `door_south`, `soffit_s`, `rear`, `roof_curbs`, `roof_low`,
  `pier_back`; `-- --noter` gives `st_front_noter` and `door_subway_low_noter`.

Every render and the one Chrome session held a `render-lock.mjs` slot (owner `craig_418`).

Frame: grid G from NOTES.md, origin (-294.912, -36.072), TH 1.1°, +u east (S Craig St), +v north, h = Z - 5.43. The
model is `CRAIG_418`: 18 mesh objects, 772 tris, 11 materials, `SIGN_1` / `SIGN_2`.

Evidence:
- `hero.mjs verify craig_418 --accept-iou "<placeholder>"` and `hero.mjs stats craig_418`, re-run. Numbers match
  NOTES.md. `hero/verify.json` now carries my placeholder waiver text; the export pass re-runs verify with the real one.
- Google Street View, Sep 2026, pano at 420 S Craig, heading 268 (viewed only, nothing saved or traced). **Tenant
  confirmed: Subway** in the north bay (yellow "SUB" / green "WAY" letters on the grey fascia, "Open" sign by the door
  at the north end of the bay). The south bay has no sign, a grey siding fascia over a dark lip, a green arrow decal,
  and butts against the Chase addition's white pilaster. The brick middle pier and the stepped Subway / Rose Tea pier
  are as modelled.
- No Google 3D oblique session: the massing judgement rests on the lidar fit (roof residuals at target, 0 model-only
  cells) and on NOTES' top-down reading.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median abs residual 0.144 m (target 0.15), p95 0.815 m (target 1.0), 0 model-only cells, 37 cells. The DSM bias (-0.14) is explained in NOTES (smoothed contractor DSM, unit tops smeared into neighbour cells). Fascia tops 10.19 / 10.36 sit on the lidar bands (h 4.76 / 4.93), ~5.6 m over the sidewalk, which matches the pano. Outline follows the lidar front (skewed u = 14.05 - 0.067 v) and craig_414's S wall on the N side (0 coplanar overlaps with craig_414 in the cross-check). |
| Massing | 4 | One-storey slab draining west, two front fascias of different heights, 8 RTUs. All 11 massing solids are closed with positive volume. Unit layout reads like NOTES' top-down description (`top.png`, `obl135.png`). Not confirmed against Google 3D in this pass. |
| East (S Craig St) elevation | 5 | Matches the pano bay for bay: white return against the Chase pilaster; south bay with vertical grey lap siding, dark lip and soffit, transom, big pane, single glass door, sidelight and white jamb panel; full-height red brick middle pier; Subway bay with flat siding fascia, `SUBWAY` panel, dark-green transom, two panes, door at the N end with sidelight, "Open" sign south of the door; half of the brick Subway / Rose Tea pier. Recesses 0.45 / 0.38 m read in `st_se.png` and `soffit_s.png`. |
| S / W / N faces | 3 | S and N are party walls (Chase, craig_414) in dark painted block: correct, hidden in the sim. The rear (3 m over the yard) is plain massing with a metal flashing; nobody has seen it, so plausible but unverified. No rear door invented, which is right. |
| Roofs | 2 | Membrane plane and units are right. **Against it:** the white seal-curb strips along v 2 and v 7 are flat boxes on a roof that rises 0.31 m over their length, so they float up to 0.24 m above the membrane at the W end (defect 2, `roof_curbs.png`); and none of the intended unit louvres / fan grilles were built because of an h-vs-Z bug (defect 3). |
| Entrances & street | 3 | Both public doors are in the right place, at grade, with no steps; collider risers are all ≤ 0.05 m and nothing blocks the approach (piers only 0.03 m proud). **Against it:** the recess floors, thresholds and door-glass bottoms were set from the DEM 0.8 m out on the sidewalk, but the DEM (= the sim's terrain) rises toward the face: at the Subway door the terrain at the glass line is 4.85–4.90 against a threshold top of ~4.78, so the threshold and 7–12 cm of the door bottoms are buried and the concrete recess floor is invisible under the terrain along both bays (defect 1). |
| Ground contact | 4 | All skins start at the buried base Z 4.16, below the sidewalk (4.56–4.89 at the face) and ~1–2 m below the rear yard, so nothing floats. Only the door-bottom burial above is wrong. |
| Model quality (web) | 4 | 772 / 60k tris, SHADOW 152 / 3k, COLLIDER 515 / 16k, 11 materials with shared names, glass double-sided and named `*Glass*`, opaque materials culled, detail objects `cm_collide = 0`, no zero-area faces. **Against it:** a dark/grey z-fight on the south soffit (defect 4, visible as speckle in `soffit_s.png`) and a small open slot at the back of the middle pier (defect 5). Other coplanar pairs are same-material or hidden (party faces, coping ends). |
| Signs | 4 | `SIGN_1` "SUBWAY" and `SIGN_2` "Open" are 10-tri boxes with `text`, largest face to the street, wording confirmed in the pano. No invented sign on the south bay. The two-colour SUBWAY logo needs a `data/signs.json` style at integrate (hand-off). |

## Lidar metrics (re-run)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.144 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.815 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | 0.4233 | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.8642 | |
| cells_lidar_only_beyond_1m | 282 | explained |
| cells_model_only_beyond_1m | 0 | 0 ✔ |

**The waiver reason in NOTES.md is fair.** The footprint is only ~150 m², so the 6 m ring dominates the union.
`src/_audit.json` puts the lidar-only cells on the Rose Tea block (way/324870282, same roof level, now craig_414's
hero), Chase (way/853372508) and its overhang, the Forbes-Craig Apartments, and the rear / street trees, plus the
10-cell wedge of our OSM outline that craig_414 covers. None is model geometry we are missing.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. Recess floors, thresholds and door bottoms are below the terrain.**
- **Where:** `F_E_skin` (recess floors from `floor_slab()`, thresholds from `door()`, door glass), both bays. Subway
  door v 8.55..9.34 at about W (-282.02, -26.88); south door v 2.82..3.86 at about W (-281.60, -32.48). Cause:
  `walk(v)` in `src/facades.py` samples the DEM at u = front + 0.8, and `sill()` / `floor_slab()` use it.
- **What happens** (`audit.txt`, TERRAIN and RECESS FLOOR TOP): the DEM rises toward the face (it is interpolated
  across the footprint toward the 1.5 m higher rear yard). At the Subway door the terrain at the glass line (w -0.36)
  is **4.854 / 4.876 / 4.901** (v 8.55 / 8.95 / 9.34); the threshold top is ~4.78 and the floor slab top **4.768**,
  so the slab is 6–14 cm under the terrain and the door bottoms are buried 7–12 cm. At v 9.8 the slab is 4.785 against
  terrain 4.88–4.92. The south bay is 2–7 cm under (slab 4.664 vs terrain 4.68–4.72 at v 3.34). The sim draws the
  same 1 m DEM, so in the app the sidewalk surface runs into the recess, covers the concrete floor and eats the door
  bottom rails. Walking still works (the player stands on the terrain and stops at the door glass).
- **Fix:** take the levels from the terrain inside the recess, as craig_414's export pass did: raycast `REF_terrain`
  (fallback DEM) at w ∈ {-d + 0.02, -d/2, 0} and v at both jambs and the middle; sill = max + 0.01, and give
  `floor_slab()` per-end tops = max over w at that v + 0.01. Expect a Subway sill of ~4.91 and a south sill of ~4.78.
  Keep the door heads (6.85 / 6.80) or raise them by the same amount so the leaves stay ≥ 2.0 m; raise kick plates
  whose top falls below the new floor. Re-run `renders/review/audit.py` and check that the slab top is ≥ the terrain
  everywhere in the recesses.

**2. The roof seal-curb strips float up to 0.24 m above the membrane.**
- **Where:** `F_Roof_detail` (`CRAIG_418_TRIM_DETAIL`), the S strip u 3.0..11.0, v 2.00..2.14 and the N strip
  u 3.0..11.0, v 6.86..7.00 (world about (-291.9..-283.9, -34.0) and (-292.0..-284.0, -29.0)). The loop
  `for (u0, u1, v0, v1) in ...: zt = max(rz(...)) + 0.06; gbox(RD_, ..., zt - 0.12, zt, ...)`.
- **What happens:** each strip is a flat box at the high (E) end of an 8 m run on a roof that rises 0.0388 m/m
  (0.31 m). The top is 0.068 m over the membrane at u 10.8 but **0.363 m** at u 3.2 (`audit.txt` ROOF DETAIL), so the
  bottom hangs 0.24 m in the air at the W end, and the strips have no bottom face. `roof_curbs.png` shows two white
  planks floating over the roof; it is visible in every aerial and from the Forbes-Craig Apartments.
- **Fix:** build each strip as a sloped solid with per-corner Z = `rz(u, v) - 0.06` / `rz(u, v) + 0.06` (the E/W strips
  too, for consistency), e.g. through `MB.face` with the four corners, or `MS["prism"](..., lambda u, v: roof(u, v) - 0.06, lambda u, v: roof(u, v) + 0.06, [WHITE])`
  (h units). Re-run the probe: top - membrane should be 0.06 ± 0.005 everywhere.

### LOW

**3. No unit louvres or fan grilles were built (h vs Z mix-up).**
- **Where:** `src/facades.py`, the ROOFS loop `for nm, u0, u1, v0, v1, zt in UNITS:`. `UNITS` stores `top` in **h**
  (`top = roof(...) + dh`, ~5.0), while `zb = max(rz(...)) + 0.12` is world **Z** (~9.5), so `zt - zb < 0.4` is always
  true and every unit is skipped. `F_Roof_detail` has 40 tris = only the 4 curb strips; all 8 `M_RTU_*` are plain
  grey boxes (`roof_curbs.png`, `obl135.png`). This is the same bug the craig_414 review called "the craig_410
  h-vs-Z bug".
- **Fix:** use `zt = Z(top)` in that loop (or store Z in `UNITS`). Then the louvre panel spans `zb .. zt - 0.15` on the
  E face at u1 + 0.012 and the fan grille sits at `zt .. zt + 0.02`. Check that the louvre quad is not coplanar with the
  unit face (0.012 m off is fine) and that the grille top is not coplanar with the unit top (+0.02, fine).

**4. Dark lip vs siding z-fight under the south fascia.**
- **Where:** Z 7.84, w -0.10..0, v 0..4.93 (about u 13.5..14.05). `M_Parapet_S`'s bottom face (`MAT_SidingGrey`,
  w -0.6..0) is coplanar and same-facing with the bottom of the dark lip box in `F_E_skin` (`MAT_MullionDark`,
  `"FTDL"`), 0.505 m² (`audit.txt` COPLANAR). The soffit quad (`rect_z` at Z 7.84, w -0.45..-0.10) is also coplanar
  with the parapet bottom but in the same material (1.75 m², harmless). `soffit_s.png` shows grey/dark speckle along the
  lip underside. It is seen by anyone on the sidewalk looking up at the south bay.
- **Fix:** start the parapet higher where it is hidden: build `M_Parapet_S` from `Z_S_LIP0 + 0.005` (and
  `M_Parapet_N` from `Z_N_TRIM0 + 0.005`) so the facade soffit / lip own the underside; or drop the `D` face from the lip
  box and let the parapet's grey show. The first keeps the dark lip reading from below.

**5. Open slot at the back of the middle pier.**
- **Where:** the middle pier in `F_E_skin`, v 4.93..5.20, w -0.45, Z 10.19..10.36 (about W (-281.4, -30.9)). `pier()`
  builds sides `"FTLR"` (no back). South of v 5.2 the pier rises 0.17 m above `M_Parapet_S` (top 10.19), so its open
  back shows a 0.27 × 0.17 m dark slot under the pier coping, and the coping overhangs the parapet by 0.17 m there
  (`pier_back.png`). Visible only from the roof or the Forbes-Craig Apartments.
- **Fix:** add the back face (`"FBTLR"`) to the middle pier, or extend the pier back to w -0.62 under its coping.

**6. Rear flashing is stepped.** `F_W_detail`: 4 flat segments on a rear edge that rises ~0.1 m over 10 m, so the
flashing steps ~2.4 cm per segment. Cosmetic; if touching the file, build it as one strip with per-end Z, as
craig_414's export pass did.

**7. Hand-offs (not model defects).**
- `data/signs.json`: `SIGN_1` "SUBWAY" (sans bold; Subway yellow ~#f2b700 for "SUB", green ~#008c15 for "WAY", no
  background; if per-word colour is not supported, use the green and note it), `SIGN_2` "Open" (small, red/white
  light-box style on dark).
- The S party face above the Chase one-storey addition (v 0, Z ~9.4..10.19) is our parapet's grey end; check from
  Forbes / Craig in the app that the procedural Chase block covers the rest of the S wall.
- If craig_414 is not shipped, put the N line back to OSM and restore `M_RTU_1b` (NOTES "Integration").
- Landscape: the cast-iron lamp post with hanging basket at about W (-280.4, -25.5), the Rose Tea streetery deck from
  about W (-279.5, -27) north, the S Craig sidewalk and brick kerb strip.

## Uncertainties (not scored as defects)

- The south bay's tenant: no sign in the Sep 2026 pano (green arrow decal, seating inside). Modelled as seen.
- The rear wall and any rear door: never seen from the ground (tree, yard).
- Recess depths (0.45 / 0.38 m) from oblique proportions, ±0.1 m.
- Massing not checked against Google 3D obliques in this pass.

## Fixes after review (export pass, 2026-12-13)

All fixes are in `src/facades.py` (re-runnable; the previous version is kept as `src/facades_preexport.py.bak`, the
pre-fix .blend as `src/_preexport.blend.bak`).

1. **Recess floors, thresholds, door bottoms (medium): fixed.** New `ground_z()` raycasts `REF_terrain` (falls back to
   the DEM). `recess_ground(v, d)` takes the highest terrain at w = -d + 0.02, -d / 2 and 0. `floor_slab()` is now
   piecewise along the front (breaks at the door jambs, mullions and every 1/6 of the bay), each station top =
   recess_ground + 0.01. `sill()` = the highest recess_ground at both jambs and the middle of the doorway + 0.01 (and
   never under the slab). Sills: south 4.68 -> **4.779**, Subway ~4.78 -> **4.911**. Door heads go up so the leaves stay
   2.05 m (south 6.80 -> 6.829, Subway 6.85 -> 6.961). The kick plates follow the highest floor over their span.
   `audit_after_fix.txt` RECESS FLOOR TOP: the slab is 0.01–0.06 m above the terrain at every probe (it was 0.02–0.14
   below). `fix_door_subway.png`, `fix_door_south.png`.
2. **Roof seal curbs (medium): fixed.** Each strip is a closed `sloped_box` whose corners are `rz(u, v) - 0.06 / + 0.06`.
   The E/W strips stop at the N/S strips so no faces overlap. The audit probe gives top - membrane = 0.060 at all 9
   points (it was 0.068–0.363). `fix_roof_curbs.png`.
3. **Unit louvres / fan grilles (low): fixed.** `UNITS` now stores the top in world Z, so all 9 units get the E-face louvre
   and the 7 bigger ones the top fan grille. `F_Roof_detail` has 78 tris (it was 40). `fix_roof_low.png`.
4. **South soffit z-fight (low): fixed.** `M_Parapet_S` / `M_Parapet_N` start at `Z_S_LIP0 + 0.005` / `Z_N_TRIM0 + 0.005`,
   so the facade lip and soffits own the underside. The audit no longer lists the 0.505 m² dark/grey pair, or the
   1.75 / 1.81 m² same-material soffit pairs. `fix_soffit_s.png`.
5. **Middle pier slot (low): fixed.** The middle pier is built `"FBTLR"` (closed back). `fix_pier_back.png`.
6. **Rear flashing (low): fixed.** One sloped strip with Z taken separately at each end. The roof is a plane and the rear
   wall is straight, so it follows the edge exactly. `fix_rear.png`.
7. **Hand-offs: not model work.** Left for the integrator as listed above: the signs.json styles, the Chase S-face check,
   the craig_414 dependency and the landscape items.

`audit_after_fix.txt`: there are 16 coplanar same-facing overlaps (there were 21). Every remaining one is hidden or
renders the same: massing/parapet party faces, pier tops under the coping, coping ends and mullion/frame touches. There
are 0 overlaps with craig_414. The audit's final "probes near party line" step still stops on an appended craig_414
object, the same way it did in the review run.

Verify (`hero/verify.json`, re-run with the real waiver): roof median 0.143, p95 0.815, model-only 0,
iou_lidar_tolerant 0.4233 (waived: neighbours and trees, none inside the outline), gate ok.
Stats: 876 tris in Blender, 11 materials, shadow 152, collider 596.
Pack (`--glass-id`): 55.1 kB, 8 meshes / 11 primitives, 856 tris, ok.
Manifest `data/heroes/craig_418.json`: hideProcedural [], 3 viewpoints, cmu false.
