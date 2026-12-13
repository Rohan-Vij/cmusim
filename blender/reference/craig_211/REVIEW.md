# 211 S. Craig St. (`craig_211`, OSM way/173057617): independent fidelity review

Reviewer pass 3, 2026-12-13. I did not build this model and changed nothing in it. The .blend was never saved: every
probe and render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts and outputs, all in
`renders/review/`:
- `audit.py` → `audit.txt`, `lidar_only.json`: object audit (bounds in grid G, tris, materials, `cm_collide`, `text`,
  bottom vs DEM), massing closure, buried-glass check, coplanar scan, lidar-only classification. Adapted from the
  beeler_5111 review with craig_211's grid (+5.07 deg, no origin offset).
- `probe.py` → `probe.txt`: the door-jamb planes, the 9.70 tops, stoop treads and street faces, porch decks and yard
  stair, the porch roof's N face, the rear window.
- `multi.py`: WORKBENCH renders `top`, `obl000`..`obl315`, `st_head_on`, `st_nw`, `st_sw`, `cu_entry`, `cu_steps_n`,
  `cu_steps_s`, `cu_up`, `rear_e`, `rear_se`, `porch`, `air_rear_ne`, `air_rear_se`, `air_front`.
- `verify.txt`: `hero.mjs verify craig_211` (no waiver).

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `craig_211`), released after use.
Not CMU: the manifest needs `"cmu": false`.

Model: `CRAIG_211` in `blender/craig_211.blend`. It has 26 mesh objects, 3,074 tris and 12 materials, with `SIGN_1`.
It is built by `src/massing.py` + `src/facades.py` (facades re-runs massing).

Evidence used (Google imagery viewed only, never saved or traced). The interactive Street View page rendered black,
as it did for the facade pass, so I viewed the panos as static Street View thumbnails:
- Street View Sep 2026, pano `KVnCd…` (far side of S. Craig):
  - heading 95, pitch 5: the whole ground and second floor of 211, the arch section N of it, and the portico;
  - zoom on the portico and plaque;
  - heading 100, pitch 30 up: cornice, brackets, mansard, dormers of 209 / 211 / the corner house.
- Street View Sep 2026, pano `olXQf…` (Winthrop corner), heading 45: the corner house's flight and the brick cheek wall.
- Street View Nov 2024, pano `HqMB4…` (Winthrop St), heading 310: the rear gable end and the porches behind the fence.
- Google Maps place card for 211 S Craig St (Dec 2026): **Neuraville Inc**, software company, floor 1. This confirms
  NOTES. The owner photo on the card shows a black oval hanging sign "Neuraville" (undated).

## Scorecard (1-5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof:** median 0.041 m, p95 0.172, bias -0.041, `cells_model_only_beyond_1m` 0. Model max 17.47 (chimney cap), lidar chimney returns to 17.58. **Outline:** iou_osm 0.900. **IoU gate missed:** `iou_lidar_tolerant` 0.425. My audit puts all 196 lidar-only cells outside 211's outline: 209 (79), the corner house (75), 15 multi-return tree cells, and 27 solid / low cells. The solid / low cells are 209's and the corner house's cornices, which overhang their OSM fronts (u -266.2..-265.8, z 12.8-14.0, v 123-125 and 135-139), and yard structures behind 209 (u -248..-245). **The `--accept-iou` waiver in NOTES is justified.** |
| Massing | 5 | Front block, ~61 deg slate mansard, gabled dormer, crowned flat roof, the two party-wall chimney halves, the rear ell (N half of a party-ridge gable) with its chimney, and the porch shed roof all sit on the NOTES fits. All 9 massing solids are closed with positive volume. The only miss is the porch roof's top edge, ~0.2 m over the returns at u -255.5..-255.0 (L1). |
| W face (street) | 4 | **Matches `KVnCd…` h95 closely.** Measured from the red downspout (s 0) to the middle portico pilaster (s 5.85), the upper windows are at s ≈ 1.0 / 3.05 / 4.9 (model 0.98 / 2.98 / 4.90) and the ground-floor windows at ≈ 1.0 / 3.1 (model 0.95 / 3.05). **Checked and right:** navy frames with red sash; cream sills and lintels; blinds (the middle upper window half-blind); the gas meter next to the downspout; the cream water table with two recessed panels; the red downspout into the N red scroll bracket; the navy box cornice; the dark slate mansard with a white-trimmed gabled dormer centred over the middle window; the shared portico (three cream pilasters, red blocks, two red half-glazed doors under navy-framed transoms, lanterns on the outer pilasters); the wall handrail on the brick N of the steps. **Misses:** z-fighting on all four door jambs (M1); the plaque reads "211" (M3). |
| N / S faces | 4 | Both are party walls and correctly plain. The S face above 9.70 is exposed, because the procedural corner house stands 0.38 m back from the real (flush) row line (L3, not a 211 defect). |
| E face / rear | 3 | Mostly ASSUMED, and NOTES says so. **Confirmed by `HqMB4…` h310:** the two levels of open wooden porches under a shed roof, with posts, railings and a stair down to the yard. **Not confirmed:** the rear gable end in that pano has a door on a raised landing with a black steel stair, a window above it near the party line, a grey electrical panel and a white conduit. The model has one ground-floor window and blank brick above (L4). Which half of the shared gable owns the door is not clear from the pano. |
| Roofs | 4 | Flat membrane main roof (crown 16.31), mansard, ell roof (27 deg to the N), porch roof (23 deg to the E), chimney caps with flue pots, ell ridge cap and back-edge flashing all agree with the returns. Two problems, both at the 209 party line and visible only from the air: the porch roof meets craig_209's ell roof with a step of up to 0.6 m, and its top edge overshoots by 0.2 m (L1). |
| Entrances & street | 5 | **Main door** (211, Neuraville Inc), world (-276.42, 104.56): reached up 211's flight, which runs down to the N. The treads are 6.441 / 6.262 / 6.082, so 4 risers of 0.18 come up from the sidewalk (DEM 5.89-5.90 at the foot, v 130.24) to the landing at 6.62. The threshold is 6.64. **Corner house's flight:** treads 6.448 / 6.276 / 6.104 / 5.932, sidewalk 5.76 at the foot, which gives 5 risers of ≈ 0.17. This matches `olXQf…` h45 (5 risers, brick cheek wall, stone coping). **Collider:** the landing's street face is ~0.75 m high and its iron rail is `cm_collide 0`, so a straight walk from the kerb stops at the face. This is faithful: the rail closes the street edge in the pano. The approach is the N steps. **Rear:** the yard stair has risers 6.62 → 6.438 → 6.257 → 6.075 → 5.894, then grade 5.78. Every riser is ≤ 0.35. |
| Ground contact | 5 | Massing to Z_BASE 4.44, 0.8-1.6 m under the DEM. The stoop is buried to 5.51 (0.2-0.4 m under grade). The rails and the downspout shoe sit on grade (bottom − DEM -0.02..-0.08). Porch posts and stair go 0.1 m into the yard. The BURIED list is empty: no glass below grade. |
| Model quality | 4 | 3,074 tris (≤ 60k). SHADOW 124 / 3,000, COLLIDER 2,064 / 16,000. Glass is `MAT_Glass` only and double-sided; the other materials are back-face culled. 0 degenerate faces, and `cm_collide 0` on all TRIM / RAIL / SIGN detail. The 12 materials are within the pack budget: the pack regroups them to ≤ 8 meshes, as for craig_207. The coplanar scan found the four door-jamb z-fights (M1) and some up-facing overlaps that are visible only from above (L2). |
| Signs | 3 | `SIGN_1` is a 34-tri oval prism (≤ 48, so the runtime would draw on it) in the right place: s 3.95, z 8.28, between the middle ground-floor window and the portico, as in the pano. Its text is a `(...)` note, but the plaque is legible as the house number **211** (M3). |

## Lidar metrics (re-run, no waiver)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.041 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.172 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | **0.425** | ≥ 0.95 gate ✘ (waive), ≥ 0.97 target ✘ |
| iou_osm | 0.900 | |
| cells lidar-only / model-only > 1 m | 196 / 0 | model-only 0 ✔ |
| model_max_z / dsm_max_in_footprint | 17.47 / 17.30 | chimney cap; raw chimney returns to 17.58 |

My classification (`renders/review/lidar_only.json`): 79 cells in 209 (way/173057616) and 75 in the corner house
(way/173057618, "Michael J. Feigel, DMD LLC"). The rest are 15 multi-return (trees), 16 solid > 4 m and 11 low < 4 m. Those
27 are all in the ring outside every outline: the row's cornices in front of 209 and the corner house, and yard
structures and fences behind 209 and the corner house. **None is inside 211's outline.** Waiver reason for the manifest:
"all lidar-only cells are 209 S. Craig (way/173057616), the corner house (way/173057618), their cornices in front of
the OSM line, or trees and yard structures; none inside 211's outline (src/_audit.json, renders/review/lidar_only.json)".

## Prioritized defects

### HIGH

None.

### MEDIUM

**M1. Z-fighting on all four door jambs of the shared portico (navy reveal coplanar with the cream pilaster sides).**
- **Where:** `F_W_Street_skin` (`CRAIG_211_FACADE_W`), `facade_w()` in `src/facades.py`.
  - Each pilaster shaft is `w.mb.box(p0, p1, 0.0, OFF + 0.20, FF, P_CAP, WHITE, "FLR")`. It starts at w 0.0, the
    massing face, so its side faces run through the skin and the door opening's reveal.
  - Each `door()` hole is revealed back to GW with the navy frame material (`W.holes.append((d0, d1, z0, zh, True, GW, frame))`).
  - The navy reveal and the white pilaster side therefore share a plane over w GW..OFF (u -266.10..-266.01), z 6.62-9.02.
  - Example (`probe.txt`): v 128.98 facing -v, the N jamb of 211's door, world ≈ (-276.43, 104.98). The other three are
    at v 128.18 (+v), 127.72 (-v) and 126.92 (+v).
  - The pilaster bases (`p0 - 0.03 .. p1 + 0.03`, w 0..OFF+0.23) also push 3 cm into each doorway at FF..FF+0.22.
- **Effect:** flickering white / navy stripes on the door jambs. They show from the steps and the landing, where every
  player walks, and in any oblique view of the entrance.
- **Fix:**
  - Start the shaft, base and capital boxes at w = OFF (on the skin face), not at 0.0. The navy reveal then stays
    the only face in the jamb plane.
  - Or keep w 0.0 and clip each pilaster's side faces to w ≥ OFF where it borders a door hole.
  - Keep the bases out of the door openings: clamp `p1 + 0.03` / `p0 - 0.03` to the door edges at the doors.
  - Re-run `facades.py`, then `renders/review/audit.py`: no `PaintNavy` / `TrimWhite` COPLANAR line at v 128.98 /
    128.18 / 127.72 / 126.92.

**M2. The arched passage between 209 and 211 is built by neither lane (cross-lane).**
- **Where:** S. Craig front, from 209's dark downspout to 211's red downspout. That is v ≈ 133.85..135.9 at u -265.98,
  world ≈ (-276.77, 109.83) to (-276.95, 111.87), **inside 209's OSM outline (v 133.80..139.92)**.
- **Disagreement:** NOTES says the passage is 209's, and craig_209's NOTES ("Facades" and "Landscape hand-off") says
  it is 211's. So the 209 front shows solid wall where a ~1.2 m open round-arched passage leads to the back yard.
- **Evidence:** `KVnCd…` h95.
  - Reading left to right: 209's dark downspout and grey conduit; an open round brick arch (dark, with a door frame
    deep inside); above it a bricked-up window with a dark sill and lintel; then 211's red downspout and gas meter.
  - 211's three bays fit exactly between the red downspout and the middle portico pilaster: 5.85 m, matching OSM.
    The dormer is centred on that span. The N party-wall chimneys straddle v 133.80 (lidar).
  - So 211's outline and model are right, and the arch is N of it. In the up view (h100 p30), the navy box cornice
    and dark slate run on ~1 m N past the red bracket over the arch section before meeting 209's grey cornice and
    brown shingles. The arch section is half 211-style above the cornice.
- **Fix:** no change to craig_211. Hand it to the **craig_209** lane (or integrate). 211's lane may not build it,
  because it lies inside 209's outline and would overlap 209's M_Main. That lane should:
  - build the open arch, ~1.2 m wide, sill at sidewalk level, round head ≈ 2.4-2.6 m, running back as a dark
    passage, with the blocked window over it, in its front at about s 4.0..6.1 from 207's line;
  - continue 211's navy cornice and dark slate ~1 m N of v 133.80.
  - Mention the passage in both manifests' notes.

**M3. `SIGN_1` is legible: it is the house number "211", not an illegible plaque.**
- **Where:** `SIGN_1` (`CRAIG_211_SIGN_DETAIL`), u -266.13..-266.10, v 129.63..130.07, z 8.15-8.41, world ≈ (-276.55,
  105.82). Its `text` is "(blue oval plaque N of 211's door: wording not legible in Street View)".
- **Evidence:** `KVnCd…` h95, zoomed on the portico. A pale blue oval with a light rim, between the middle window
  and the portico, reads "211". The SKILL rule is to give legible panels their real wording.
- **Fix:** set `ob["text"] = "211"` in `facades.py`. Optionally lighten its colour: the real oval is a paler sky blue
  than `MAT_SignNavy` (0.23, 0.33, 0.40). Do not change the shared material for this; use the signs.json background.
  At integrate, add a `data/signs.json` entry for `craig_211/SIGN_1`: serif or sans "211" in white / cream on a pale
  blue (#7f9fbe) background, centred. NOTES "Sign style wishes" should say so.

### LOW

**L1. Porch roof vs craig_209's ell roof at the party line (v 133.80), and the porch roof's top edge.**
- **Where:** `M_PorchRoof` / `M_Porch_Upstand` (`CRAIG_211_MASSING`). Their N faces are at v 133.80, z 13.62-16.96
  (`probe.txt`).
- **Model vs craig_209:** 211's plane gives 16.93 / 16.70 / 16.23 / 15.75 / 15.28 at u -255.5 / -255 / -254 / -253 /
  -252. craig_209's `M_Ell_S` has a flat 16.36 to u -252.85, then 0.683/m down. The step between them reaches +0.57 m
  (211 higher, u -255.5) and -0.61 m (209 higher, u -253).
  - Where 211 is higher, its 0.22 m slab leaves a ~0.35 m slot over 209's roof into the porch.
  - Where 209 is higher, 209's brick ell wall shows above 211's roof.
- **Lidar** (`prof.py`): v 133.0-133.8 has p50 16.69 / 16.48 / 16.17 / 15.71 / 15.27, and v 133.8-134.6 has 16.53 /
  16.45 / 16.22 / 15.91 / 15.48. The real step is ≤ 0.15 m at the top edge and ~0.2-0.4 m at u -253..-252.5. The
  model's 211 plane overshoots by ~0.2-0.25 m at u -255.5..-255.0.
- **Fix:** optional. Lower the porch roof's top edge and the upstand to ≈ 16.72 (fit the top 1 m separately, or clip
  the plane at 16.72), which halves the step there. Tell the craig_209 lane that its flat (16.36) sits ~0.1-0.15 m
  under its own returns (16.45-16.53 at u -256..-255) and that its ell's S wall is the N wall of 211's open porches.
  Visible from the air only.

**L2. Up-facing coplanar overlaps (visible only from above).**
- **Overlaps found:**
  - The upper-window stone sill tops lie in the brick reveal floors at z 10.90. There are 10 hits, e.g. G (-266.09,
    132.82); the sill box `GW..OFF+0.06` overlaps the reveal floor `GW..OFF`.
  - The same pattern on the rear windows: `F_N_Ell_skin` 7.42, `F_E_Ell_skin` 7.05, `F_E_Main_skin` 13.1.
  - The corner strip's brick top (u -266.10..-265.60, v 126.50..127.95) is coplanar with the navy cap band top at
    9.70 over u -266.10..-265.98.
- **Fix:** start the sills at w OFF (only the projecting part). Or drop the reveal floor 5 mm. Set the strip top to
  9.695.

**L3. The procedural corner house stands 0.38 m behind the row line.**
- **Where:** S end of 211's front, v 127.95, from 9.70 to the cornice and mansard. The corner house's OSM front is
  u -265.60; 211's brick is at -265.98, its skin face -266.10, its cornice -266.32. The cornice and skin end in a
  0.5-0.7 m return over the corner house.
- **Evidence:** in the pano the row is flush, with one continuous navy cornice to the Winthrop corner. The lidar
  cornice returns of the corner house are at u -266.0..-266.2, z 13.7-13.8 (lidar-only cells at v 123-125).
- **Fix:** not this lane. At integrate, consider moving the corner house's front to u -265.98, either with an
  outline override or with a future corner hero (NOTES already says such a hero must not rebuild the stoop or the
  portico). Otherwise note it in the manifest.

**L4. Rear gable end details (ASSUMED in NOTES).**
- **Where:** `F_E_Ell_skin` / `F_E_Ell_detail`, u -249.90, v 127.95..131.45.
- **Evidence:** `HqMB4…` h310 (Nov 2024) shows on the brick gable end, near the party ridge:
  - a door on a raised landing reached by a black steel stair along the wall;
  - a narrow window beside the door;
  - a window above, near the party line;
  - a grey electrical panel;
  - a white conduit.
  The model has a single window at s 1.80, 7.05-8.75, and blank brick above. The pano is oblique and partly hidden by a
  tree, so it is not clear whether the door is 211's half or the corner house's.
- **Fix:** optional. If the export lane reads the door as 211's (N of the ridge), move the window up a floor, add the
  door at the landing level, and add the steel stair (as RAIL detail plus collider treads). Otherwise keep the model
  and the ASSUMED note.

**L5. The iron sign bracket at the portico's N end, and the Neuraville sign.**
- **Bracket:** `KVnCd…` h95 shows a black scroll bracket arm at the top of the N outer pilaster (≈ s 4.45, z 9.5)
  and a matching one at the S end that carries the corner house's blue oval sign. The model has neither.
- **Sign:** the Maps owner photo (undated) shows a black oval "Neuraville" sign hanging from such a bracket. The Sep
  2026 pano shows 211's arm empty.
- **Fix:** optional. Add the N bracket arm (`MAT_TrimDark`, detail, `cm_collide 0`). Add no Neuraville SIGN unless a
  dated photo shows it hanging now; record the tenant in the manifest `note`.

**L6. Manifest and integrate notes.**
- **Manifest:**
  - `"cmu": false`; `hero.mjs manifest` has no flag for it, so add it by hand.
  - `--accept-iou` with the reason above.
  - name "211 South Craig Street"; note "Neuraville Inc (software company, floor 1)", the shared stoop and portico
    built whole (both doors), the arch hand-off (M2), and the assumed rear.
  - `hideProcedural`: none. The corner house stays procedural and sits behind the stoop, whose landing reaches its
    wall at u -265.60.
- **Entrance walk (acceptance 4):** start on the sidewalk N of the stoop at world (-277.23, 106.37), heading S up the
  four 0.18 risers. y should rise 5.90 → 6.62. Then turn E into the door at world (-276.42, 104.56). A straight walk E
  from the kerb stops at the 0.75 m landing face behind the rail, which is faithful. Record a viewpoint looking at the
  door from the N steps.
- **Trees:** run `tree_hero_clash.py --hero craig_211` for the rear-yard trees by the porches.

## Not defects (checked)

- **Window and door positions** agree with the pano within ~0.1 m. The door (s 4.82..5.62) and the corner door
  (6.08..6.88) flank the middle pilaster on the party line.
- **Red downspout and N red bracket** are on the N party line, and the S red bracket on the S one, as in the up view.
- **Stoop:** 211's flight runs down to the N, with a black iron rail on the street edge of the landing and the steps
  and a wall handrail on the brick. The corner flight runs down to the S with 5 risers. Both match the panos.
- **Party-wall chimney halves** stop at v 133.80, with caps on the same line as craig_209's halves (no coincident faces).
- **The porch's open N side** (v 133.80) is closed by craig_209's solid ell, whose S wall is at v 133.80 from 5.26 to
  its roof. No hole remains once both heroes are in.
- **Materials** are shared names and values with craig_207 / craig_209. The 12 materials pack into ≤ 8 meshes.

## Fixes after review (export pass, 2026-12-13)

All in `src/facades.py` (re-run headless; it rebuilds the massing and facades, box-UVs every mesh, verifies and saves).

- **M1 fixed (door-jamb z-fighting).** Every portico box (pilaster shafts, bases, capitals, architrave, frieze,
  cornice, navy cap band) now starts at the skin plane w = OFF instead of w 0, so no pilaster side face lies in a door
  reveal plane. The pilaster bases are clamped to the door edges (no 3 cm into the doorways). Re-running
  `renders/review/audit.py` (output `hero/_audit_after.txt`): the PaintNavy/TrimWhite COPLANAR hits at the four jamb
  planes are gone, and so is the strip-top/cap-band hit at 9.70.
- **M2 handed off (arch passage).** Not buildable here (inside 209's outline). It is written into the manifest `note`
  for craig_209 / integrate: the open round-headed arch, the blocked window above it, and the navy cornice and slate
  running about 1 m N past v 133.80.
- **M3 fixed (plaque).** `SIGN_1` text is now `"211"`. The pale sky-blue style (about #7f9fbe, white or cream
  lettering) goes in the manifest note for the integrate step's `data/signs.json` entry. The shared `MAT_SignNavy`
  material is unchanged.
- **L1 fixed (up-facing coplanar sills and lintels).** Sills and lintels in `sash()` and `plain_window()` now start at
  w = OFF (only the projecting part), so their tops and undersides no longer share planes with the reveal floors and
  ceilings. The brick strip top behind the corner house's half of the portico is now 9.695. The remaining hits the
  audit reports at those heights (overlap widths 0.05-0.09 m) are an artifact of its axis-aligned bbox test on the
  5.07 deg rotated grid (0.98 m x sin 5.07 deg = 0.087 m). The faces only abut.
- **L5 done (bracket).** Added the empty black iron scroll bracket arm (wall plate, 0.8 m arm, diagonal brace) at the
  portico's N end, s 4.28, z 8.95-9.55 (`MAT_TrimDark`, TRIM_DETAIL, `cm_collide 0`). No Neuraville sign.
- **L2 (porch-roof step), L3 (corner house set-back) and L4 (rear gable door) not changed:** cross-lane or not clear
  from the imagery. They are recorded in the manifest note. The rear stays ASSUMED.
- **L6 done.** Manifest: `"cmu": false`, the `--accept-iou` reason, three viewpoints (head-on, SW, the N stoop
  approach), sources, and a note covering the tenant, stoop and portico, walk, hand-offs and integrate items.
  `hideProcedural` is empty.

Verify after the fixes (`hero.mjs verify --accept-iou`): roof median 0.041 m, p95 0.172, iou_lidar_tolerant 0.4252
(waived), 0 model-only cells, model max z 17.47. Gate ok; target missed only on IoU (explained above). Stats: 3,152
triangles in Blender (3,118 after pack), 12 materials, shadow 124 / 3000, collider 2,044 / 16000 (not collapsed). Pack:
118.7 kB, 8 meshes, 11 primitives, ok.
