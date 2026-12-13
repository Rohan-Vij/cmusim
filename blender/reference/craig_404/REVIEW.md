# 404-406 S. Craig St. (`craig_404`, OSM way/324870286): independent fidelity review

Reviewer pass 3, 2026-12-13. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from read-only scripts in `renders/review/` (Blender `-b`, no `save_mainfile`). Both render bursts and the
Chrome session each held a `render-lock.mjs` slot (`craig_404`) and released it straight after.
Model: `CRAIG_404` in `blender/craig_404.blend`: 63 mesh objects, 2,406 tris, 15 materials, 9 `SIGN_` panels, built by
`src/massing.py` + `src/facades.py` (facades re-runs massing).

Evidence used:
- `hero.mjs verify craig_404` and `hero.mjs stats craig_404`, re-run by me. The numbers match NOTES.
- `renders/review/audit.py` → `audit.txt`: per-object bounds in grid G, materials, `cm_collide`, base vs DEM, massing
  manifoldness and volume, buried-glass scan, coplanar scan and a class for every lidar-only cell (`lidar_only.json`).
  `coplanar_g.py` → `coplanar_g.txt` repeats the coplanar scan in grid G. `probe_south.py` lists the skin and roof faces
  at the rear-wing / front-block junction.
- A raw-point profile of the front hip (ref.json points in 0.5 m bands along u at v -9..-7, and along v at u 22..24).
- WORKBENCH renders in `renders/review/` (`multi.py`):
  - `top` and `obl000`…`obl315`
  - street level: `st_front` (the SV pano spot), `st_ne`, `st_se`, `st_lot`
  - close-ups: `cu_stair`, `cu_porch`, `cu_landing`, `cu_ab`, `cu_up`, `cu_junction`, `cu_junction_n`
  - aerials: `air_ne`, `air_se`, `air_sw`, `air_nw`
- Google imagery, viewed only and never saved:
  - Street View Sep 2026, pano `Z8_ZF…` (east kerb opposite 404): heading 268 at fov 80 and 30 (pitch 8-14), heading
    262 at fov 25 (stair, porch, basement), heading 290 at fov 35 (Ali Baba front and return).
  - Street View Sep 2026, pano `7nfrL…` (411 S Craig): heading 305 at fov 45 (stair from the SE, south wall, canopy).
  - Google satellite top-down (roof plan: skylight row, hips, RTUs, the rear flat block).
- Ownership: OSM has only `building=retail`; the tenants are private businesses (Ali Baba, Phantom of the Attic Games,
  Blood Eagle Tattoo, What's Good?). I agree with NOTES: **`"cmu": false`**.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.132 m, p95 0.606, bias −0.11. The raw points sit on the model hip: plateau p50 16.60–16.64 vs model 16.72 over u 19–23; the east slope 16.37 / 16.12 / 15.84 / 15.60 / 15.35 / 15.09 / 14.86 at u 24.0–27.0 vs model 16.38 / 16.13 / 15.87 / 15.62 / 15.36 / 15.11 / 14.85; the v profile at u 22–24 matches to ≤ 0.07 m. The DSM worst cells are 1 m max-of-cell smear at the RTU / vent edges and the hip shoulders. The 2 model-only cells are the 0.6 m west yard wall (NOTES is right). |
| Massing | 4 | Satellite top-down matches: the light strip roof with its row of dark skylights along the BAO wall, the front hip with its short flat top, the rear wing's hipped roof with its ridge running into the front hip, the dark rear flat block, the RTUs. All 19 massing solids are closed, positive volume. One fault: the rear roof's south eave pokes out of the front block's south wall (defect 2). |
| E front: Ali Baba (404) | 4 | SV h290 matches: beige stone tiles in stack bond, black base and head band, deep black coping, recessed black door at the south end with a sconce each side, the glazed bay under a black slatted pergola, gooseneck lamps, red brick base on the south return under a cast-stone line, two corten boards on brackets at the corner. Lamp count and positions are approximate (SV shows about three on the front plus one on the return; the model has two on the front, one at the corner, one on the return). |
| E front: 406 house | 4 | SV h268: the upper storey's two windows are in the north two thirds and the south third is blank, as modelled. A pixel fit to the front corners puts the window edges at v −8.77 / −7.56 and −6.36 / −5.10 (model −8.76 / −7.55, −6.43 / −5.27). Lettered lower sashes, deep boxed cornice with frieze, fieldstone basement, cast-stone ledge, Phantom light box over a dark lower pane, Blood Eagle panel, recessed first-floor door, black deck beam, basement door and "Open" / "What's Good" window are all in place. The red canopy is simplified to one flat slab (defect 3). |
| S / N / W faces | 3 | **South:** blank white brick above the neighbour's roof with a downspout near the front, as in SV from 411. **North:** blank above the strip (NOTES' SV from 400). **West** and the rear-wing / flat-block windows were not visible in any imagery (BAO's annex, trees) and are typical guesses (NOTES says so). |
| Roofs | 4 | Hip geometry is on the points. Shingle, membrane, skylight curbs, chimney caps, flue, vent stack and RTU louvres are present. The rear-roof eave fault is counted under Massing. |
| Ground contact | 5 | Every skin and massing object starts 0.4–1.8 m below the DEM. The stair foot post and basement rail sit 0.01–0.02 m above grade. Ali Baba door sill 5.70 on a 5.66 sidewalk; basement door 5.62 on 5.57–5.62. No buried glass. Nothing floats in any street render. |
| Entrances & approach | 3 | In this model alone the approach works: the 406 stair has 9 risers of 0.231 m from the 5.57 sidewalk to the 7.65 landing, with the rails at `cm_collide 0`; the Ali Baba door is flush; the canopy post on the sidewalk is real (SV h262 shows it) and clear of the stair. But once integrated, craig_410's block sits on half of the 406 landing (defect 1). The basement entry is reachable only with 3 cm to spare under the deck slab, and the avatar's head passes through the non-colliding beam (defect 4). The back door is boxed in (defect 7). |
| Model quality | 4 | 2,406 tris (≤ 60k), SHADOW 262 / 3,000, COLLIDER 1,876 / 16,000. Glass is `MAT_GlassDark` only, shared material names, no degenerate faces, massing closed. A few coplanar faces with different materials remain (defect 5). |
| Signs | 4 | All nine `SIGN_` panels are plain ≤ 10-tri boxes. The wording I could read in SV is right: "OAKLAND NAILS" (canopy board), "PHANTOM / OF THE / ATTIC / GAMES", "BLOOD EAGLE / TATTOO" (panel), "BLOOD / EAGLE" and "TATTOO / STUDIO" (lower sashes), "Open", "WHAT'S GOOD". The two corten Ali Baba boards are not legible in SV either, so their `(...)` notes are right. `SIGN_3` needs a dark-text style at integrate (defect 8). |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.132, `roof_residual_p95_abs` 0.606, `roof_bias_median` −0.11, `iou_lidar_tolerant` 0.5702,
`iou_lidar` 0.4664, `iou_osm` 0.8093, `cells_lidar_only_beyond_1m` 292, `cells_model_only_beyond_1m` 2,
`gate_missed` [iou], `targets_missed` [iou, model-only 2].

My classification of the 292 lidar-only cells (`audit.txt`, `lidar_only.json`), **0 inside our outline**:
- 186 inside BAO (way/121054817, hero `craig_400`) to the north.
- 91 inside the south neighbour way/324870284 (`craig_410`).
- 9 under 4 m: cars and sheds in the west lot (u −4.8..−4.6) and a high vehicle / sign plates at the S Craig curb
  (u 30–34.6).
- 5 multi-return tree cells (the S Craig street trees).
- 1 solid > 4 m at u −2.3, v 5.4, h 4.3, in BAO's lot: a light pole or BAO's annex edge.

The IoU waiver NOTES proposes is justified. The 2 model-only cells (world (−312, −3), (−312, −2)) are the thin west yard
wall: its points top out at h 3.0–3.3, but the 1 m DSM only reaches 2.2 m above the DEM in those cells.

## Prioritized defects

### HIGH

**1. After integration, craig_410's block stands on half of the 406 landing, in front of the Phantom / Blood Eagle
door.**
- **Where:** our landing `F_Porch_deck_stair` at u 27.32–27.90, v −12.20..−11.15, Z 7.65, world ≈ (−286.0, 0.0), and the
  door recess at u 27.2, v −11.75..−10.20.
- **Evidence:** craig_410 NOTES (grid origin (−312.031, −17.05), +4.7°) put its north wall at v₄₁₀ 14.45. Converted into
  our grid G that is v −11.61 at u 27.95 and v −11.58 at u 15. Its NE notch (u₄₁₀ 27.90..29.50, v₄₁₀ 13.75..14.45)
  converts to u 27.95..29.55, v −12.31..−11.61. So the notch clears our stair (u 27.9..29.55, v −12.30..−11.15), but
  **west of u 27.95 craig_410's roof block (coping Z 8.73) still runs north to v −11.6**. That is 0.6 m into our 1.05 m
  landing, standing 1.08 m above it, and 0.15 m into the door recess. Behind our wall (u < 27.2) the overlap is hidden
  inside our massing, and our south skin starts at Z 8.30 above their roof, so the landing is the only visible clash.
  SV h262 shows the dentist bay's north pier ending at our landing's south edge.
  If craig_410 is not integrated, the procedural way/324870284 (north edge v −11.43..−11.36, roof about Z 8.0) buries
  the stair and the landing instead (NOTES "Integration notes" already says so).
- **Fix:** no change to craig_404. In craig_410, extend the NE notch west to u₄₁₀ ≈ 27.15 (our front skin at u 27.2),
  or put its north wall at v₄₁₀ 13.75 (v −12.31 here) for u₄₁₀ > 27.15. The integrator should check both heroes together
  with a probe walk: up the stair, onto the landing, to the door at (u 27.2, v −11.0). If craig_410 is not integrated,
  trim way/324870284 to v −12.5 in `data/overrides.json`.

### MEDIUM

**2. The rear roof's south eave sticks out of the front block's south wall as a 5 m dark ledge.**
- **Where:** `M_Roof_Rear` (`CRAIG_404_MASSING`), the part of its eave rectangle (u 9.90..20.0, v −12.45..−6.40) at
  u 15.0..20.0, v −12.45..−12.20, Z 13.95–14.28. World ≈ (−297.5, −1.5) to (−292.5, −1.1). It cuts across the front
  block's frieze (`F_HS_skin`, Z 13.55–14.45, face at v −12.37) just under the front roof's eave (14.55–14.75).
- **Evidence:** `cu_junction.png` (and the dark bar high on the south wall in `st_se.png` and `air_se.png`). NOTES
  says the rear roof's east end is "buried inside the front roof", but east of u 15 its eave is 0.6 m below the front
  eave and 0.25 m outside the front-block wall, so it is not buried. Satellite and SV from 411 show a clean front-block
  south wall with only the cornice.
- **Fix:** in `massing.py`, give `M_Roof_Rear` an L-shaped outline. Keep the eave rectangle at u 9.90..15.0, and for
  u 15.0..20.0 pull the south edge inside the front block (v ≥ −12.0) and the north edge to v ≤ −6.65. That part is
  hidden under the front roof anyway. The ridge and the west hip are unchanged, so verify should not move. Re-run
  facades.py, then check `cu_junction` again.

### LOW

**3. The porch canopy is simplified to one flat slab.**
- **Where:** `M_PorchCanopy` (u 27.32..28.95, v −11.90..−6.75, top 10.45 → 10.35), `F_Porch_canopy_trim` and
  `SIGN_3` (u 29.0, v −11.45..−10.40, Z 9.98–10.42).
- **Evidence:** SV h268 (fov 30) and 411 h305 show that the red fascia is not one straight line. South of the post
  (over the door and landing) the canopy is higher and full depth, and its front falls a little to the south. North of
  the post (over the Phantom window) it is lower and shallower, joined to the south part by a fascia that slopes down
  from the post. The "OAKLAND NAILS" board stands on top of the south fascia, not on its face.
- **Fix (optional):** split the canopy at the post (v −9.62). Keep the south part as built. Make the north part about
  0.3 m lower with its front about 0.4 m nearer the wall, and join them with a sloped fascia. Raise `SIGN_3` so its
  bottom sits on the fascia top (about Z 10.40–10.85). Keep the lidar band (10.30–10.40) in mind; the returns are sparse.

**4. The basement entry (What's Good?) has 3 cm of headroom, the avatar's head passes through the beam, and NOTES
says the beam collides when it does not.**
- **Where:** the basement door at u 27.2, v −9.10..−8.45, sill 5.62, world ≈ (−286.4, 2.4). The deck slab
  (`F_Porch_deck_stair`, underside Z 7.45, collides) and the black front beam (Z 7.05–7.45, in `F_Porch_detail`, which
  is `cm_collide 0`).
- **Evidence:** facades.py emits `PD` (the beam) with `collide=False`, but NOTES' Entrances table says "The beam is
  a panel, so it stays in the collider and stops the player short of this door". The real clearance is 7.45 − 5.62 =
  1.83 m against the 1.8 m player (`src/player/motor.ts` HEIGHT), so the player can walk in, but the head passes through
  the visible beam. SV h262 / h290 show a black handrail going down at the door, so the real entry is probably a few
  steps below the sidewalk. Our terrain can't model that.
- **Fix:** fix the NOTES sentence. Optionally, make the beam collidable only if the export pass's probe walk shows the
  player stuck halfway. Otherwise leave it, so crouch-free access stays. Have the export probe confirm the walk reaches
  the door.

**5. Coplanar faces with different materials (small z-fight strips).** From `coplanar_g.txt`:
- The north stair stringer's inner face (`F_Porch_detail`, `MAT_PaintRed`) lies on the deck slab's south face
  (`F_Porch_deck_stair`, `MAT_CastStone`) and on the end beam (`MAT_MullionDark`). This is at v −11.15, u 27.9..28.6,
  Z 7.05–7.65, world ≈ (−285.8, 0.4), and it is visible from the stair. Fix: put that stringer at v −11.19..−11.15 (outside the
  deck) instead of −11.15..−11.11, or inset the deck face 0.01 m.
- The two upper window reveals' bottom faces (`F_HF_skin`, `MAT_PaintWhite`) lie on the sill tops (`F_HF_detail`,
  `MAT_CastStone`) at Z 11.00, u 27.2..27.32, v −8.76..−7.55 and −6.43..−5.27. Fix: raise the sill top to 11.01, or
  drop it to 10.99.
- The house-front ledge top (`F_HF_skin`, `MAT_CastStone`) lies on the landing top (`MAT_Fieldstone`) at Z 7.65,
  u 27.32..27.38, v −12.2..−11.15. Fix: drop the ledge strip 0.01 m where the landing covers it.
- The rest are same-material or hidden contacts (Ali Baba front / return corner skins, frieze ends, massing bottoms).

**6. The stair is solid blocks down to Z 5.2.** The real stair has open wooden treads on red stringers with open
risers (SV h262 shows the vines and shrubs through it). The blocks are good for the collider, but they read as a solid
mass from the side (`st_se`, `cu_stair`). Optional fix: keep the solid steps as a collider-only object
(`hide_render` is not exported, so use separate thin treads + stringers for the visual and leave the blocks collidable
with a dark material), or simply accept it.

**7. The back door can't be reached.** The flat block's west door (u 5.85, v −11.75..−10.85, sill 6.30) opens onto a
yard closed by `M_WestWall` (u 0.85..1.5, top 9.40, no opening), `M_RearLowRoof` to the north and craig_410 to the south.
NOTES' Entrances table says "from the west lot". It was never seen in imagery. Fix: either add a gate opening in the
west wall, or note the door as a private yard door and drop "from the west lot" from NOTES.

**8. Sign styles for the integrate step (data/signs.json is shared, so not a lane change).**
- `SIGN_3` "OAKLAND NAILS": the real board is light grey-green with dark letters, but the panel is `MAT_MetalGrey`
  and would draw white-on-grey. It needs a dark `colour`.
- `SIGN_5` (the Phantom light box) and `SIGN_8` ("Open" neon) are lit signs, so a `glow` entry fits.

**9. NOTES housekeeping.** The massing "Elevations" section still says "BLOOD CASTLE" and "Blood Castle Tattoo"
(the facade section corrects it), and it has the beam-collider sentence from defect 4. Update both so the export pass
and the integrator don't read stale facts.

## Notes for the export pass

- Manifest: `"cmu": false`. Waiver text, roughly: "IoU 0.57: all 292 lidar-only cells lie outside the building: the
  attached BAO (craig_400, 186), the south neighbour way/324870284 (91), S Craig street trees, lot cars and curb
  vehicles; 0 inside the outline, masked IoU 0.995. The 2 model-only cells are the 0.6 m west yard wall below the DSM
  threshold."
- Do not hide way/324870284: it is a separate building (craig_410). Coordinate defect 1 with that lane / the integrator.
- Viewpoints: the east kerb of S Craig opposite 404–406 (u 39.6, v −9.3) looking W, and the stair foot (u 31.5,
  v −12.5) looking W up the stair.
- Probe walks: (1) from the sidewalk at (u 31, v −11.7) hold KeyW west up the stair to the door at u 27.2. (2) From
  (u 31, v −8.8) walk west under the deck to the basement door. (3) From (u 32, v −5.4) walk west to the Ali Baba door.

## Fixes after review (export pass, 2026-12-13)

All fixes are scripted in `src/massing.py` and `src/facades.py`. `facades.py` re-runs massing, adds the box UVs (1 unit = 1 m)
to every mesh, verifies and saves. `src/check_fix.py` is a read-only check of the new rear roof and SIGN_3.
The renders are in `renders/export/` (cu_junction, st_se, cu_stair, cu_up, cu_landing).

| Defect | Severity | Outcome |
|---|---|---|
| craig_410 roof block on the 406 landing / door | high | **Not changed here, as the review advised.** The fix belongs in craig_410 (another lane's model): extend its NE notch west to u 27.15 in our grid (v410 13.75 north wall east of u410 27.15), then walk up the stair to the door at the integrate step. This is recorded in NOTES "Integration notes" and in the manifest `note`. |
| Rear roof's south edge shows as a 5 m ledge | medium | **Fixed.** `M_Roof_Rear` is now built by `rear_roof()` as one closed L-shaped solid: the eave rectangle u 9.90..15.0, v -12.45..-6.40, then east of u 15 the south eave steps in to v -12.0 (0.2 m inside the front wall, Z 14.37, under the 14.60 wall top). It keeps the west hip and the ridge (h 9.35, v -9.425) and ends in a buried gable at u 20. It is manifold (0 non-manifold edges). `cu_junction.png` no longer shows the ledge. |
| Canopy is one flat slab | low, optional | **Partly.** `SIGN_3` "OAKLAND NAILS" now stands on top of the front fascia (Z 10.38-10.83, u 28.96..28.99) instead of on its face. I did not split the canopy: a lower north part as described would cut across the Phantom light box (top 10.40) as modelled. |
| Basement-entry headroom / beam collider | low | **NOTES corrected.** The slab collides and leaves 1.83 m over the 5.62 sill; the beam is `cm_collide 0`. A probe walk needs the integrated building (the app reads `public/data/buildings.json`), so it is left to the integrate step: walk from (u 31, v -8.8), world about (-283.5, 2.6), west to the door. The player can also crouch (1.25 m). |
| Coplanar z-fighting strips | low | **Fixed.** The north stringer is now v -11.19..-11.15 and the treads and nosings stop at v -11.19. The stringer's faces are now only back-to-back with the deck and tread faces, never coplanar in the same direction. The upper window sills' tops are at 10.99, 0.01 m below the reveal bottoms. The front ledge's top is at 7.64, under the 7.65 landing and deck. |
| Solid stair blocks | low, optional | Accepted as is (the stepped solid is the collider). |
| Back door can't be reached | low | **Recorded as a private yard door** in NOTES. The lidar shows the west wall continuous, and the door was never seen, so I added no gate. |
| Sign styles for `data/signs.json` | low | Shared file, left to the integrate step: `SIGN_3` dark letters on the light grey-green board; glow on `SIGN_5` (Phantom light box) and `SIGN_8` ("Open" neon). This is noted in the manifest `note`. |
| Stale NOTES text | low | **Fixed.** The Elevations section now says Blood Eagle, and the Entrances rows are corrected. The massing table's `M_Roof_Rear` row and the totals are updated. |

**Verify after the fixes** (`hero.mjs verify craig_404 --accept-iou ...`): `ok`. `iou_lidar_tolerant` 0.5702 (waived),
`roof_residual_median_abs` 0.132 m, `roof_residual_p95_abs` 0.606 m, `cells_model_only_beyond_1m` 2 (the thin west yard
wall), 292 lidar-only cells (BAO, the south neighbour, street trees and cars; none inside our outline). The roof change sits under the front roof, so it does not change the lidar fit.

**Stats, export and pack:** 2,414 Blender triangles, packed to 2,324 visual triangles in 8 meshes and 13 primitives, 118.5 kB.
`SHADOW_CRAIG_404` 270 tris, `COLLIDER_CRAIG_404` 1,884 tris (no collapse). `hero/pack.json` `"ok": true`.
Manifest `data/heroes/craig_404.json`: `cmu: false`, no `hideProcedural` (the south neighbour way/324870284 is the
hero craig_410), 3 viewpoints, sources.
