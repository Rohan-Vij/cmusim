# 213 S. Craig St. (`craig_213`, OSM way/173057618): independent fidelity review

Reviewer pass 3, 2026-12-13. I did not build this model and changed nothing in it. The .blend was never saved: every
probe and render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts and outputs, all in
`renders/review/`:
- `audit.py` → `audit.txt`, `lidar_only.json`: object audit (bounds in grid G, tris, materials, `cm_collide`, `text`,
  bottom vs DEM), massing closure, buried-glass check, coplanar scan, lidar-only classification. This is craig_211's
  review script with the slug changed (same grid, +5.07 deg).
- `probe.py` → `probe.txt`, `probe2.py`: imports `public/models/craig_211.glb` in place (session only) and lists
  211's stoop, portico, strip and iron faces against this hero's street front.
- `multi.py`: WORKBENCH renders with craig_211.glb loaded for context: `top`, `obl000`..`obl315`, `st_head_on`,
  `st_sw`, `st_nw`, `cu_door`, `cu_up`, `win_far`, `win_front`, `win_corner`, `stair`, `rear`, `air_front`, `air_sw`,
  `air_rear_se`, `air_rear_ne`.
- `verify.txt`: `hero.mjs verify craig_213` (no waiver).

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `craig_213`), released after use.
Not CMU: the manifest needs `"cmu": false`. Per the lane brief, no person's name appears here; the signs show none
legibly.

Model: `CRAIG_213` in `blender/craig_213.blend`, 34 mesh objects, 2,894 tris, 12 materials, `SIGN_1` and `SIGN_2`.
It is built by `src/massing.py` + `src/facades.py` (facades re-runs massing).

Evidence (Google imagery viewed only, never saved or traced; static Street View thumbnails):
- `olXQf…` (Sep 2026, SW corner of Craig / Winthrop):
  - heading 70: the whole S end of the street front, the Winthrop face end-on, and the hedge;
  - narrow-FOV zooms on the oval hanging sign (heading 33) and the nameplate (heading 34).
- `KVnCd…` (Sep 2026, far side of S. Craig), heading 118: the front of 211 + 213 square on.
- `J3mpv…` (Nov 2024, Winthrop St opposite the addition), heading 325: the Winthrop face, bay, ell, addition, stair
  and gate.

## Scorecard (1-5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof:** median 0.027 m, p95 0.103, bias -0.027, `cells_model_only_beyond_1m` 0, 19 cells compared. Model max 17.44 (chimney cap); DSM max in footprint 17.41. **Outline:** iou_osm 0.861 (the measured S wall is 0.15 m S of OSM, as NOTES says). **IoU gate missed:** `iou_lidar_tolerant` 0.5636. I re-ran the classification. All 103 lidar-only cells are in the ring outside 213's outline: 75 in 211 (way/173057617), 5 in 209, 6 multi-return (trees), and 17 solid / low cells. The solid / low cells are 211's cornice in front of its OSM line (u -266.5..-266.3, v 130-133, z 13.0-13.3), 211's rear ell / porch edge (u -249.3, v 131.6-133.5), yard fences and the raised-yard clutter (u -248..-244), and one 7 m object at the Craig / Winthrop corner (G -268.3, 122.2, the stop sign / pole area). **None is inside 213's outline. The `--accept-iou` waiver in NOTES is justified.** |
| Massing | 4 | Main block, slate mansard with one gabled dormer, crowned flat roof, shaped S parapet with its ramp, two S chimneys, the rear ell (26 deg down to the S, ridge on the party line at 211's 15.76), the brick bay, the one-storey addition and the rear chimney all sit on the NOTES fits. All 11 massing solids are closed with positive volume. The one known miss: the mansard uses 211's section for a seamless row, while the lidar here has a gentler lower slope and a steep curb near the top, so the model is 0.3-0.7 m high at u -264.8..-264.5 (L6). Documented and defensible. |
| W face (street) | 4 | **Matches `KVnCd…` h118 and `olXQf…` h70.** In the square-on pano the upper windows are over the S door (s ≈ 1.0) and over the two ground-floor bays; the ground-floor windows are in those two bays. The gap from the S pilaster to the first window frame is about one window width. The model has s 0.98 / 3.04 / 5.10 upstairs and 3.04 / 5.10 below, with the pilaster edge at s 1.45, so the gap is ≈ 1.05 m. **Checked and right:** navy frames, red sash, cream sills and lintels, blinds; the cream base with two basement grilles; the red corner downspout into the S scroll bracket; the navy box cornice; the corbelled brick band; the dormer; the nameplate in the pier between the portico and the first window; the oval sign on an iron arm, hung at right angles to the wall just S of the portico. 211's strip is left alone below 9.70 (`probe.txt`: 213's skin stops at v 126.50, the same plane u -266.10 as 211's strip, and nothing overlaps). **Misses:** the wall handrail along the S flight is missing (L3), and the nameplate is too small (L4). |
| S face (Winthrop) | 4 | **Matches `olXQf…` h70 and `J3mpv…` h325.** Column A has a ground-floor window and a third-storey window with blank brick between them. Column B has a window on every floor. The front ~4 m is blank brick. Also right: the white coping and scroll ends, the chimney breasts, the dark downspout near the rear corner, the bay's tall window and cap, the ell's two white sashes with the patterned corbel cornice, and the small blue-grey-framed window in the addition. **Misses:** the addition siding reads olive-tan where the real boards are a dark warm brown (L2), and the red downspout down the bay's W corner is missing (L5). |
| E face / rear | 3 | Mostly not visible from public views. NOTES marks the back door and the upstairs window ASSUMED, which is honest. The concrete-based ell back wall and the flush rear chimney are plausible. The rear landing reads as a 1.6 m concrete pedestal on DEM grade (M1). |
| Roofs | 5 | Crowned membrane main roof, parapet ramp and coping, chimney caps with flue pots, the ell's sloped roof with its level 13.84 strip at the corbelled S cornice, the bay cap where the scroll comes down, the addition shed roof with flashing up the ell wall and two vent pipes. Nothing floats, and the joins to 211 (main roof, mansard, ell ridge) are back-to-back on v 127.95. |
| Entrances & street | 4 | **Main door** (213's red door, built by craig_211), world (-276.31, 103.31). It is reached by 211's S flight: treads in v 125.33..126.45, about 5 risers of 0.17 up to the 6.62 landing (`probe.txt`). 213 adds nothing in that path: its cream base face at u -266.13 only bounds the inner edge of the flight. **Winthrop stair:** 11 risers of 0.148, treads 0.325, from the hedge line (4.67) up to the yard landing at 6.30. The handrail (E side) and gate are `cm_collide 0`, so nothing blocks the walk. **Back door (ASSUMED):** landing 6.30 → step 6.46 → threshold 6.64. Every riser is ≤ 0.35. **Problem:** the landing's N and E edges drop 1.5-1.6 m to the DEM with no edge (M1). |
| Ground contact | 5 | Massing to Z_BASE 4.35, 0.4-1.5 m under the DEM. Skins are buried 0.4-1.4 m. Detail shoes sit on grade (bottom − DEM -0.03..-0.09). The stair is buried 0.23-0.36 m. The stair rail starts on the first tread (4.82). The BURIED list is empty: no glass below grade. |
| Model quality | 4 | 2,894 tris (≤ 60k). SHADOW 224 / 3,000; COLLIDER 1,718 / 16,000. Glass is `MAT_Glass` only and double-sided; the other materials are back-face culled. 0 degenerate faces. `cm_collide 0` is on all TRIM / RAIL / SIGN detail. 12 shared material names and values (row set). The coplanar scan found the same sill / reveal-floor overlaps that craig_211's review flagged and its export pass fixed (25 hits, visible only from above), plus one 5 cm red / brick sliver at the corner bracket (L1). The other coplanar pairs are hidden: massing faces behind the 0.12 m skins, faces inside the main block's rear wall, and same-material pairs. |
| Signs | 4 | `SIGN_1` (10 tris) and `SIGN_2` (44 tris, ≤ 48) are where the panos show them, and both have `(...)` notes. Neither is legible at the available resolution; the oval's centre word may be "DENTIST", but not reliably. The plaque's size and shape and the oval's colour are slightly off (L4). |

## Lidar metrics (re-run, no waiver)

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.027 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.103 m | ≤ 1.0 ✔ |
| iou_lidar_tolerant | **0.5636** | ≥ 0.95 gate ✘ (waive), ≥ 0.97 target ✘ |
| iou_osm | 0.861 | |
| cells lidar-only / model-only > 1 m | 103 / 0 | model-only 0 ✔ |
| model_max_z / dsm_max_in_footprint | 17.44 / 17.41 | chimney cap |

Waiver reason for the manifest: "all lidar-only cells are 211 S. Craig (way/173057617), 209 S. Craig, 211's cornice in
front of its OSM line, the corner pole, or trees, fences and raised-yard structures behind the row; none inside 213's
outline (src/_audit.json, renders/review/lidar_only.json); roof median 0.027 m, p95 0.103 m, 0 model-only cells".

## Prioritized defects

### HIGH

None.

### MEDIUM

**M1. The rear yard landing is a free-standing 1.6 m pedestal in the sim.**
- **Where:** `F_Entry` (`CRAIG_213_ENTRY`). The landing is u -249.87..-248.60, v 123.25..124.90, top 6.30; world
  ≈ (-259.19, 101.50). The DEM around it is 4.7-4.8. See the render `renders/review/rear.png`.
- **Why:**
  - NOTES puts the landing at the raised rear yard's level. The lowest lidar returns at u -249.8..-247.3,
    v 122-128 are 6.15-6.95, which supports that. `J3mpv…` h325 shows the yard behind the timber retaining wall and
    fence at the top of the stair.
  - The sim's terrain is the 1 m DEM (4.7), so the landing stands alone. Its N face (v 124.90) and E face
    (u -248.60) are bare 1.5-1.6 m concrete drops with no rail.
  - A player who climbs the stair and steps past the door walks off a 1.6 m edge. Seen from the yard side, the landing
    reads as a grey block.
- **Fix:** do one of these.
  - **(a) Hero-side, preferred if the export lane keeps the back door:** extend the slab over the raised yard inside
    213's lot, about u -249.87..-247.3, v 123.25..127.90, top 6.30. Stay clear of v 127.95 (211's yard). Close the
    E and N edges with a retaining face, timber (`MAT_WoodDeck`) or concrete, buried below the DEM. Add a black iron
    rail (`MAT_TrimDark`, RAIL_DETAIL, `cm_collide 0`) on the E edge where it faces the parking pad.
  - **(b) Minimal:** add the iron rail on the landing's open N and E edges, plus a 0.1 m collider kerb so the walk
    stops there.
  - Either way, keep the "raised rear yard" landscape hand-off in the manifest note. The yard is shared with 211,
    whose yard stair lands at 5.78, so the final grade belongs to landscape.

### LOW

**L1. Coplanar faces seen only from above (sills in reveal floors), and the corner bracket sliver.**
- **Where:** the same pattern craig_211's review flagged (its L2) and its export pass fixed. 213's `sash()` /
  `plain_window()` helpers were copied from 211 before that fix:
  - `F_W_Street_skin`: 10 hits at z 10.90, e.g. G (-266.13, 126.97);
  - `F_S_Main_skin`: 10 hits at z 10.90, e.g. (-259.60, 121.83);
  - `F_S_Ell_skin`: 4 hits at z 10.75, e.g. (-253.30, 123.30);
  - `F_S_Bay_skin`: z 10.40 at (-255.03, 122.05);
  - `F_E_Ell_skin`: z 10.90 at (-249.76, 124.25);
  - `F_S_Add_skin`: z 7.65 at (-254.05, 121.76);
  - `F_W_Dormer_skin` / `_detail`: same material, harmless;
  - the S scroll bracket (`F_W_Street_detail`, `MAT_AwningRed`) shares the S skin's face plane (`MAT_BrickRed`) over
    0.05 x 0.12 m at G (-266.12, 121.86), z 13.78. That can flicker at the corner.
- **Fix:**
  - Port 211's fix: start the sill and lintel boxes at w = OFF, so only the projecting part is built.
  - Push the bracket's S face 5 mm proud of v 121.86, or end it at the skin.
  - Re-run `renders/review/audit.py`. Hits that remain with overlaps of 0.05-0.09 m are the bbox artifact of the
    rotated grid that craig_211's review describes.

**L2. The addition siding is too light and too olive.**
- **Where:** the siding faces of `F_S_Add_skin`, `F_E_Add_skin`, `F_S_Add_detail` and `F_E_Add_detail` (and the
  `M_Addition` walls), around G (-252.9, 121.8), world (-262.68, 99.02).
- **Why:** they use `MAT_WoodDeck`, linear (0.36, 0.29, 0.21), which renders tan / olive (`renders/f_winthrop.png`,
  `win_far.png`). In `J3mpv…` h325 the boards are a weathered dark warm brown. NOTES also says "dark brown".
- **Fix:** give the siding its own material, e.g. `MAT_WoodSidingBrown` at about linear (0.12, 0.07, 0.04). Keep
  `MAT_WoodDeck` as is, because craig_211's porches share it. That makes 13 materials; check that `model-pack.mjs`
  still reports ≤ 8 meshes.

**L3. The wall handrail along the corner house's stoop flight is missing.**
- **Where:** 213's street skin above 211's S flight, v 126.45 → ≈ 125.25, face u -266.10.
- **Why:** both `olXQf…` h70 and `KVnCd…` h118 show a black iron handrail on 213's brick. It runs from the landing
  down to the S beside the steps (211 built only its own wall rail on the N side and the street-side rails).
- **Fix:** add a round rail (`MAT_TrimDark`, RAIL_DETAIL, `cm_collide 0`) on 2-3 wall brackets 0.08 m out
  (u ≈ -266.18), about 0.9 m above the nosings: ≈ 7.55 at v 126.45 down to ≈ 6.70 at v 125.25, with a short level
  return at the landing. Keep it off 211's strip (v ≥ 126.50).

**L4. Sign panels: the plaque's size and shape, and the oval's colour.**
- **`SIGN_1`** (u -266.13, v 125.90..126.45, z 7.89-8.29):
  - The real nameplate is three stacked blue-grey bars with gold rims. The top bar has a small rounded crest.
  - It fills about three quarters of the pier between the S pilaster and the first window, so it is about 0.75 m wide,
    not 0.55.
  - **Fix:** widen it to about v 125.80..126.45 (stay ≥ 0.05 m off the window frame), keep it a plain box, and keep
    the `(...)` note.
- **`SIGN_2`:** the oval's face is a pale periwinkle blue with a gold rim and red lettering. The centre word may be
  "DENTIST", but the upper and lower lines are not legible.
  - **Fix:** keep the `(...)` note. Optionally extend it to say the centre word is probably "DENTIST" but unconfirmed.
  - At integrate, a `data/signs.json` style (pale blue face about #8fa6d8) is optional, because nothing is drawn.
  - Never put a name on either panel.

**L5. Small details on the Winthrop face.**
- A red downspout runs from the parapet's rear scroll down the bay's W corner to the addition roof, at about
  G (-255.75, 122.05), z 9.8-16.2 (`J3mpv…` h325). Add it as TRIM detail, `cm_collide 0`.
- The gate at the top of the stair looks like grey timber pickets in `J3mpv…`; the model has black iron
  (`F_Entry_rail`). This is optional.
- The cream base wraps the corner onto Winthrop for at least the first metre (`olXQf…` h70, behind the hedge).
  The model's brick runs to the ground there. This only matters until the landscape hedge exists. The optional fix is
  a 1-2 m return of the cream base at u -266.1..-264.5.

**L6. The mansard section is 211's, not this house's own fit.**
- **Where:** `M_Main` mansard face, u -265.62..-264.38. The lidar sits 0.3-0.7 m under the model at
  u -264.8..-264.5, with raw misfits of -0.6..-0.8.
- **Why it was kept:** NOTES keeps the section on purpose, so the row meets 211 with no step.
- **Fix:** none. Record it in the manifest note as a known deviation.

**L7. Manifest and integrate notes.**
- **Manifest:**
  - `"cmu": false` (add it by hand).
  - `--name "213 South Craig Street"`.
  - `--accept-iou` with the reason above.
  - `hideProcedural`: none.
  - `sources`: OSM way/173057618 and USGS 3DEP 2024.
  - The note: dental office (per OSM, no names); the door, portico, stoop and lanterns are craig_211's; the back door
    is ASSUMED; the mansard deviation (L6); the landscape hand-offs from NOTES. Those are: the Winthrop sidewalk
    `sidewalk_winthrop_31_59` in `data/landscape/craig_fifth.json` runs up to 1.6 m inside the S wall, and the real
    walk is about v 118..120; the yew hedge at v 120.0..121.7, about 2.3 m; the raised rear yard at about 6.3.
- **Entrance walk (acceptance 4):**
  - Start on the S. Craig sidewalk S of the stoop at world (-276.85, 100.33) (G -266.9, 124.4).
  - Head N (world heading ≈ 355) up 211's S flight: about 5 risers of 0.17, y 5.76 → 6.62.
  - On the landing at world ≈ (-276.96, 102.73), turn E (heading ≈ 85) into the door at (-276.31, 103.31).
  - A walk E from the kerb straight at the first window stops at the 213 wall behind the stoop rail. That is
    faithful.
- **Viewpoints:**
  - head-on from the far kerb, G (-282, 125), heading 85, pitch 12;
  - the SW corner, G (-272, 116) ≈ world (-281.2, 91.5), heading 55, pitch 12;
  - the Winthrop view of the addition, G (-249.8, 115.4), heading 295.
- **Trees:** `public/data/trees.json` has no tree within G u -272..-243, v 114..130, so expect
  `tree_hero_clash.py --hero craig_213` to report 0.
- **Cross-lane, for integrate only:** craig_211's `REVIEW.md` and `renders/review/lidar_only.json` print this
  building's OSM `name` tag, which is a person's name. This lane's brief keeps such names out of the model and
  manifest, and 211's manifest does not repeat it. Integrate may want to scrub the 211 review text. This lane did not
  touch it.

## Not defects (checked)

- **211's portico zone:** 213's skin stops at v 126.50 below 9.70 and covers s 0..1.45 above it. 211's strip end face
  at v 126.50 and 213's skin end are back-to-back. Nothing is coplanar where it shows (`probe.txt`).
- **The iron arm:** 211's only bracket arm is at its N end (v 129.4-129.6), so 213's S arm for `SIGN_2`
  (v 125.99-126.07, z 9.15-9.70) is not a duplicate. The oval hangs 2.7 m over the S flight's treads, so there is
  head room.
- **211's S flight passes into 213's wall** (its tread blocks run to u -265.60). The overlap is inside the masonry and
  hidden. The treads stay walkable.
- **Party line:** the main roof, mansard and ell ridge meet craig_211's at v 127.95 at the same heights (15.76 ridge,
  16.20 mansard top). The faces are hidden back-to-back.
- **Winthrop stair:** it sits E of the OSM outline (u -249.87..-248.87) on open ground. No neighbouring building
  outline is there (ref.json neighbours).
- **Glass naming, budgets and signs:** `hero.mjs stats` reports ok.

## Fixes after review (export pass, 2026-12-13)

All edits are in `src/massing.py` and `src/facades.py`. Re-run them headless: facades.py re-execs massing.py, rebuilds
every facade collection, box-UVs every mesh (1 unit = 1 m), verifies and saves. The pre-pass backup is
`src/_pre_export.blend.bak`. The check renders are in `renders/export/` (`rear`, `air_rear_se`, `air_rear_ne`,
`win_far`, `cu_door`, `st_sw`, with craig_211.glb loaded); they held the `craig_213` render-lock slot and released
it.

- **M1 fixed: the rear yard is no longer a pedestal.**
  - **Slab:** the landing became a concrete yard slab inside 213's lot: u -249.87..-247.30, v 123.25..127.90, top
    6.30. It stays off 211's v ≥ 127.95.
  - **Edges:** a buried timber retaining face (`MAT_WoodDeck`, down to DEM − 0.3 = 4.33) closes the S edge E of the
    stair, the E edge and the N edge.
  - **Fences:** colliding 0.9 m board fences stand on the S edge E of the stair (in line with the gate, over the
    parking pad) and on the N edge (211's yard is 5.2-5.8).
  - **E edge rail:** black iron. Its top rail, bottom rail and posts are in `ENTRY`; the pickets are `RAIL_DETAIL`
    with `cm_collide 0`.
  - **Collider check:** `hero/collider_check.py` imports the packed glb and ray-casts `COLLIDER_CRAIG_213`. It hits
    the E top rail at u -247.37 (z 7.22), the mid post at z 6.80, the N fence at v 127.86, the S fence at v 123.29,
    and the slab top at 6.30. The yard collapse decimation did not run.
  - **Stair:** the top riser from the stair onto the slab is still 0.148.
  - **Hand-off:** the raised-yard grade stays a landscape hand-off in the manifest note.
- **L1:**
  - **Fixed:** the red gutter lip and the corner scroll bracket now end 5 mm proud of the Winthrop skin plane. The
    `F_W_Street_detail` / `F_S_Main_skin` AwningRed / BrickRed hit at z 13.78 is gone from the re-run audit
    (`hero/_audit_after.txt`).
  - **No change needed, artifact:** 213's `sash()` / `plain_window()` already start the sill and lintel boxes at
    w = OFF (the craig_211 fix was in place before this pass). The sill / reveal-floor hits that remain all overlap
    by 0.08-0.09 m. That is the axis-aligned bbox artifact on the 5.07 deg grid (0.98 m x sin 5.07 deg = 0.087 m)
    that craig_211's export pass describes. In wall-local coordinates the sill top (w OFF..OFF+0.06) and the
    reveal floor (w GW..OFF) only share the edge at w = OFF.
- **L2 fixed:** the addition's siding (`M_Addition` walls, the S / E siding skins, laps and corner boards) uses a new
  `MAT_WoodSidingBrown`, linear (0.12, 0.07, 0.04). `MAT_WoodDeck` keeps craig_211's value and is used here only for
  the yard's retaining timber. 13 materials; pack: 8 meshes, 13 primitives, ok.
- **L3 fixed:** a black iron wall handrail on 213's brick along craig_211's S flight:
  - round rail at u -266.18 (0.08 m off the brick), 7.55 at v 126.45 down to 6.75 at v 125.30;
  - three wall brackets and both ends returned into the wall;
  - `RAIL_DETAIL`, `cm_collide 0`, off 211's strip (v ≥ 126.50) and above the cream base.
- **L4 fixed:**
  - `SIGN_1` is widened to v 125.80..126.45 (0.65 m; the window frame is ≥ 0.4 m away). Its `(...)` note now
    describes the three stacked blue-grey bars.
  - `SIGN_2`'s `(...)` note now says the centre word is probably DENTIST but unconfirmed.
  - No name appears on either panel. The optional signs.json colour (#8fa6d8) is in the manifest note for integrate.
- **L5:**
  - **Fixed:** a red downspout runs from the parapet's rear scroll (a leader out of the main block's back wall at
    16.12) down the bay's W corner to the addition roof at G (-255.70, 121.93). It is TRIM detail, clear of the bay
    cap and corbels.
  - **Fixed:** the cream stone base now wraps 1.60 m onto Winthrop. The street base runs 0.03 m further so the two
    close the corner.
  - **Not changed:** the gate stays black iron. Its timber reading is in the manifest note.
- **L6 not changed:** recorded in the manifest note as a known deviation.
- **L7 done:** the manifest `data/heroes/craig_213.json` has:
  - `"cmu": false`, the name "213 South Craig Street", the `--accept-iou` reason and an empty `hideProcedural`;
  - `lighting.floorHeight` 3.5 (as 211);
  - three viewpoints: head-on (-291.9, 99.6) h85, SW corner (-281.2, 91.5) h48, Winthrop (-259.0, 92.9) h295;
  - sources: OSM and USGS 3DEP;
  - a note with the entrance walk, the craig_211-built door / portico / stoop, the ASSUMED back door, the hand-offs
    (Winthrop sidewalk, hedge, raised yard) and the cross-lane name item.

  `tree_hero_clash.py --hero craig_213` reported 0 clashes but checked 0 heroes, because this hero is not in
  buildings.json until integrate. Re-run it there; no trees are expected in the lot.

**Verify after the fixes** (`hero.mjs verify --accept-iou`):

| Metric | Value |
|---|---|
| roof median | 0.027 m |
| roof p95 | 0.103 m |
| iou_lidar_tolerant | 0.5636 (waived) |
| iou_osm | 0.861 |
| model-only cells | 0 |
| model max z | 17.44 |

The gate passes. Only the IoU target is missed, for the reason explained above.

**Stats:** 3,444 triangles in Blender (3,390 after pack), 13 materials, shadow 224 / 3000, collider 2,070 / 16000
(not collapsed). **Pack:** 129.3 kB, 8 meshes, 13 primitives, glass-id 46 punched triangles, ok.
