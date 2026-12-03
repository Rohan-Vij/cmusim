# Scobell House: independent fidelity review

Reviewer pass 3, 2026-12-03. I did not build this model. I reviewed it only and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification (adapted from
  the Boss House review). Output in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders.
- `lidar_fit.py`: raw points against the roof planes, eaves, rakes, wall faces, the N-wall object and the fire escape.
- `door_probe.py`: horizontal faces inside the assumed N door opening.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `scobell_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+28.96°):
`u = x cos + y sin` runs along the bar (larger u = ENE), `v = −x sin + y cos` across it (larger v = NNW, the lawn).
Model: `SCOBELL_HOUSE` in `blender/scobell_house.blend`, built by `src/massing.py` and `src/facades.py`: 22 mesh
objects, 6,758 tris, 10 materials (9 visual + `MAT_SignYellow`), 1 sign.

Evidence used:
- `hero.mjs verify scobell_house` and `hero.mjs stats scobell_house`, re-run. Both are identical to the facade pass.
- `audit.py`: object bounds in grid G with each bottom against the DEM; massing closure (3 volumes, 0 non-manifold
  edges, positive volume); vertical `*Glass*` faces whose bottom is > 0.15 m under the DEM 0.6 m outside (none);
  a coplanar scan; verify's masks re-run to sort the lidar-only cells.
- Raw lidar (`src/_pts.npy`) against the model, with `lidar_fit.py`.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain): `top`; 8 obliques `obl000`…`obl315`
  (60 m out, 70 m up, named by the world heading the camera looks toward); eye level `s_court`, `s_centre`, `s_east`,
  `se`, `sw`, `w_gable`, `w_fe`, `nw`, `n_lawn`, `n_door`, `ne`, `e_gable`.
- Google Maps, Dec 2026. Viewed only; nothing was saved or traced.
  - Top-down, north up.
  - 3D oblique from the S (heading ≈ 0, tilt 39°): the S face and the roof.
  - 3D oblique from the NNW (heading 151, tilt 50°): the whole N face, mostly behind the big lawn crown.
  - 3D close obliques of the N face's W half (heading 151, tilt 60–62°), from two positions.
  - 3D close oblique of the **E gable** from over Boss House (heading 240, tilt 68°), almost square on.
  - Street View was not repeated: the facade pass already covered the court and the W path, and the N side has no
    outdoor coverage.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof:** raw points sit +0.027 m (N slope, 3,246 pts, p5–p95 −0.02…+0.07) and +0.034 m (S slope, 3,579 pts, p5–p95 −0.04…+0.08) over the model planes, steady along the bar (+0.020…+0.036 per 6 m strip). Ridge 38.13 vs raw p50 38.04 / p95 38.11. **Eaves/rakes:** S eave −603.06 vs outermost raw p5 −603.09; W rake 220.85 vs p5 220.90; E rake 258.02 vs p95 258.01. (The N eave band is contaminated by the overhanging crown.) **Walls:** massing faces on the return medians (N −592.15 vs p50 −592.15, S −602.05 vs −602.03, W 221.75 vs 221.79, E 257.10 vs 257.09); the 0.06 m brick skins sit inside the return scatter. 0 model-only cells. |
| Massing | 5 | One symmetric 26.5° gable bar, ridge level and the full length, ~1.0 m eaves and 0.9 m rakes, no dormers or chimneys. Google 3D top-down and both obliques agree. The two white vent boxes and the greenish glazed hatch on the S slope sit where Google 3D shows them (about 0.25 / 0.4 / 0.5 of the length from the W end). |
| S face (court) | 4 | Google 3D from the S confirms the stone base, four window rows, and a centre bay of larger windows; the facade pass's Street View check of the column rhythm, the centre bay, the water table and the sign stands. I could not see the W section clearly in 3D (trees), so the singles there rest on the facade pass's panos. |
| W gable + fire escape | 4 | Matches the facade pass's pano C description: N window column, doors onto three landings on the ridge line, one Third-floor S window, switchback flights, apex vent. Lidar landings at 26.9 / 29.8 / 32.7 match exactly. The mid platforms may sit ~0.5 m too far south (defect 6). |
| N face (lawn) | 3 | Assumed in the facade pass. Google 3D (two close views of the W half) shows the **W end pair, a vertical downspout line, then a second pair**, where the model has two singles 3.1 m apart (defect 3). The centre and E half are behind the crown. The N ground-row windows are 1.5–1.7 m tall in the model and read as doors (defect 5). The E-end door and hood are unverified (defect 4). |
| E gable | 2 | Assumed in the facade pass ("like the W gable without the fire escape"). The Google 3D view from over Boss House shows it nearly square on: **three window columns** (one on the ridge line and one ~2.2 m either side) on the Third floor, and the centre and N columns clearly on the Second and First floors (the S column there is blurred but appears present). The model has two columns at ±2.5 m and none on the centre line (defect 1). |
| Roofs | 5 | Grey shingle, ridge cap, dark gutters both sides with downspout heads, two capped white vent boxes at the lidar positions (tops 38.60 / 38.50 vs lidar 38.6 / 38.5), the hatch 0.18 m proud. |
| Ground contact | 4 | The BURIED list is empty. Stone skins are buried 0.4–1.1 m; the fire escape's last flight foot 0.2 m; the sign, sills and doors sit above grade. The N door has two reveal ledges across its glass at the water table (defect 2). |
| Model quality (web) | 4 | 6,758 / 60k tris. SHADOW 38 / 3,000, COLLIDER 4,716 / 16,000. Massing closed; every detail object has `cm_collide = 0`; glass naming ok (`MAT_GlassDark`, double-sided); `SIGN_1` is a 12-tri box with `text`. 9 visual materials: `model-pack.mjs` will put the two smallest opaque materials into one shared `opaque` mesh to stay at 8 (allowed). Minor: the sign will draw light text on yellow unless a style is added (defect 7); `MAT_WindowFrameGreen` matches the runtime's `/window/` glazing regex (defect 8). |

## Lidar metrics

`hero.mjs verify scobell_house`, re-run 2026-12-03 and unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.199 m | ≤ 0.15 ✘ (explained below) |
| roof_residual_p95_abs | 0.325 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.194 m | |
| iou_lidar (raw) | 0.7211 | |
| iou_lidar_tolerant | **0.8479** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.8295 | |
| cells lidar-only > 1 m | 96 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 38.62 / 39.28 | the DSM max is the crown over the N eave |

**The 0.199 roof median is the DSM's max-of-cell bias on 26.5° slopes, not a geometry error.** My raw-point check gives
a median of +0.027 / +0.034 m against the model planes (`lidar_fit.py`). NOTES.md's `src/dsmcheck.py` explanation
holds. Do not lift the roof.

My classification of the 96 lidar-only cells (`audit.py`). All are in the 6 m ring and none is inside OSM.

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 71 | the N-lawn crowns (u 235–258, v −584…−590) |
| solid > 4 m | 13 | crown edges of the same trees, 5.6–11 m over grade with few points (u 235–237 and 245–257, v −584.6…−589.6) |
| high > 14 m | 2 | the big crown's top over the N eave (u 243–244.4, v −589) |
| DSM only (no points) | 6 | 5 interpolated cells under the crowns, plus the empty-cell artefact S of the S wall (u 243.1, v −607.7) |
| low < 4 m | 4 | 3 crown-edge cells, and the **2.5 m object against the N wall's E end** (u 253.3, v −589.3, 13 pts) |

None of these is Scobell House structure. **The waiver reason in NOTES.md is fair.** With these counts:
"96 lidar-only cells, none Scobell structure (renders/review/audit.py): 71 multi-return + 13 solid-edge + 2 high
cells of the N-lawn tree crowns, 5 DSM-only cells under them, 3 crown-edge low cells, the 2.5 m object at the N wall's
E end and one empty DSM cell S of the S wall; 86 compared cells only; 0 model-only cells".

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried, the massing and roof sit on the lidar to a few
centimetres, and the budgets pass.

### MEDIUM

**1. E gable window layout: three columns in reality, two in the model.**
- **Where:** `F_E_skin` / `F_E_detail` / `F_Stone_E_*` (`SCOBELL_HOUSE_FACADE_E`, `SCOBELL_HOUSE_TRIM_DETAIL`),
  u 257.10–257.26. Model columns at v −594.6 and −599.6 (2.5 m either side of the ridge line v −597.10), ground to
  Third floor. Render `renders/review/e_gable.png`.
- **Evidence:** Google 3D, near square-on from over Boss House (heading 240): the Third floor has three evenly spaced
  windows, one on the ridge line and one about 2.2 m either side (≈ 80 px spacing on a ≈ 360 px wall, so
  2.2 ± 0.3 m). The centre and N columns are clear on the Second and First floors; the S column there is blurred
  but appears present. Dark ground-row openings show at the foot. The apex has a light arched feature (the vent).
- **Fix:** in `facades.py` `gable()`, `else` branch (side E): use columns at `VR + 2.2, VR, VR − 2.2`
  (≈ −594.9, −597.1, −599.3) on `ROWS`, with `ground_row()` at each (the centre one may be the E entrance; keep a
  window unless a view shows a door). Keep the apex vent. Check that the 1.0 m windows at 2.2 m pitch stay clear of
  the 0.55 m corner strips (the outer jambs land at ≈ 2.25 m from each corner, fine).

**2. Two reveal ledges across the assumed N door's glass at the water table.**
- **Where:** N door at u 253.35–254.45 (s = `w.s_of(u=U_DOOR_N)`), `F_Stone_N_skin` and `F_N_skin`.
  `door_probe.py` finds, inside the opening:
  - `F_Stone_N_skin` `MAT_Fieldstone` soffit at z 26.600 (normal −Z), v −592.12…−592.05 (7 cm deep);
  - `F_N_skin` `MAT_BuffBrick` sill at z 26.800 (+Z), v −592.12…−592.09 (3 cm deep);
  - both span the full door width over the door glass (glass at w 0.03, z 25.77–27.02).
- **Cause:** same class as Boss House defect 1. The door hole is split between two skins (stone to `Z_WT0`, brick from
  `Z_WT1`), and `skin()` closes the clipped hole with a soffit/sill at each skin's own band edge. The water table is
  cut over the door, so the band 26.60–26.80 is open and those two faces read as a line across the door.
- **Fix:** port the Boss House fix to `skin()`: do not add a sill/soffit (rect_z) at a hole edge that was clipped to
  the skin's own z0/z1. Re-run `door_probe.py`: no Z-facing face should remain inside u 253.35–254.45 between z 26.5 and
  26.9. The 26.60–26.80 jambs are already closed by the water-table box ends.

**3. N face: the W section has a second pair where the model has two singles (and the E section likely mirrors it).**
- **Where:** `F_N_skin` / `F_N_detail` / `F_Stone_N_*`, columns `U_SINGLES` 228.36 / 231.46 (and 247.40 / 250.50 by
  the assumed symmetry); render `renders/review/n_lawn.png`, `nw.png`.
- **Evidence:** two Google 3D close views of the N face's W half (heading 151) both show, from the W corner: a pair,
  a strong vertical line (downspout), then another pair of the same spacing as the end pair (≈ 1.4–1.6 m), on all
  three upper rows plus a short ground row. The model's two singles there are 3.1 m apart. The centre and the E half
  are hidden by the crown.
- **Fix:** on the N face only, replace the singles at 228.36 / 231.46 with a pair centred at ≈ 229.9 (columns
  ≈ 229.2 / 230.6), and mirror it on the E half (≈ 248.3 / 249.7) as the assumed symmetry. Keep 234.56 / 244.30 and the
  two centre singles unless a view shows otherwise. Say in the manifest `note` that the N centre and E half are still
  assumed. Low confidence on the exact u (perspective); the pair-vs-singles rhythm is what matters.

### LOW

**4. The N entrance and hood are an assumption; the lidar object is bigger than the hood.**
- **Where:** door `F_Stone_N_skin` at u 253.9, z 24.82–27.02; hood `MAT_WhiteMetal` box u 252.9–254.9, out to
  v −590.85, z 27.08–27.26; brackets in `F_Stone_N_detail`.
- **Evidence:** `lidar_fit.py` profiles the object at u 252.1–255.7: p50 z ≈ 27.0 from the wall out to v −590.0
  (2.1 m), then 26.76 at v −589.5 and 26.3 at −589.0; p10–p90 spread 0.5–0.9 m per 0.5 m strip. That is 3.5 × 3 m,
  domed and rough: more like a clipped shrub mass than a 2.0 × 1.2 m hood. Google 3D cannot see the spot (crown).
  Separately, the E gable's centre column (defect 1) is a candidate for the main entrance.
- **Fix:** no change without imagery. Record it in the manifest `note` as assumed. If a later view shows shrubs only,
  drop the door and hood and put a ground window at u 253.9.

**5. N ground-row windows are 1.5–1.7 m tall and read as doors.**
- **Where:** `F_Stone_N_skin` / `F_Stone_N_detail`, all N columns; sill `grade + 0.12` ≈ 24.75–24.95, head 26.45.
  Render `n_lawn.png`.
- **Evidence:** the S row is 0.85 m tall (S grade 25.4–25.7). In the Google 3D close N views the ground-row windows
  look about half the height of the upper windows, i.e. similar to the S row.
- **Fix:** in `ground_row()`, raise the sill to `max(grade + 0.12, ROW_G_HEAD − 0.95)` (≈ 25.50), and extend the stone
  skin's hole only that far. `BURIED` in `audit.py` must stay empty.

**6. Fire-escape mid platforms may be ~0.5 m too far south.**
- **Where:** `F_FireEscape`, mid platforms v −600.65…−600.0 at z 28.35 / 31.25 (`MV0`, `MV1`).
- **Evidence:** `lidar_fit.py`: flat returns at 28.3 (5 points) in v −599.5…−599.0 and 31.3 in v −600.0…−599.0;
  flight returns rise northward from there (28.6 @ −599.0, 29.1 @ −598.5, 30.0 @ −598.0). Two stray returns at
  v ≈ −601.3 (27.0, 28.3) could be the last flight or planting.
- **Fix:** optional: `MV0, MV1 = −600.1, −599.3` and re-check the flights' slope (they get steeper, closer to a real
  fire-escape stair). Not needed for acceptance.

**7. `SIGN_1` will draw near-white text with no background on the yellow panel.**
- **Where:** `SIGN_1` (`SCOBELL_HOUSE_FACADE_S`), u 255.47–255.93, z 26.95–27.27, text
  "ALL DRIVERS\nTURN OFF ENGINES\n^BUILDING AIR INTAKE\n^LOCATED NEARBY".
- **Evidence:** `src/render/text.ts` `HERO_DEFAULT` is `{ colour: '#f2f2f2', background: 'none' }`; the real sign is
  dark on yellow (NOTES.md).
- **Fix (integrate step, shared file):** add `data/signs.json` → `heroes.scobell_house.SIGN_1.style`
  `{ "font": "sans-bold", "colour": "#111111", "background": "#dbb21f", "align": "center" }` with a `source` line.

**8. `MAT_WindowFrameGreen` is classed as glazing by the runtime and the packer.**
- **Where:** every sash, door frame and the fire escape (`STEEL = FRAME`).
- **Evidence:** `src/render/materials.ts:388` (`/glass|window|glazing/i`) darkens it 0.5× and finalizes it as
  `glass`; `scripts/model-pack.mjs` `glazingRole()` returns `open`, so the frames join the glass mesh group and the
  glass-id classification. 12 other heroes share the name, so a per-hero rename would split the material.
- **Fix:** none in this lane. Flag it for a runtime/pack change (exclude `/frame/` from the glazing test). Consider
  giving the fire escape `MAT_MullionDark` or a non-"window" steel name only if that change is not made.

**9. Same-material coplanar overlaps and 5 mm offsets (no visible flicker expected).**
- Window sills top at `za + 0.005` over the brick/stone reveal sills at `za` (`F_*_detail` CastStone vs `F_*_skin`),
  on every window: intended, may shimmer only at > 100 m.
- Water-table boxes overlap at all four corners (`MAT_CastStone` both sides).
- `F_S_detail` downspouts meet the `F_Roof_detail` downspout heads (`MAT_MullionDark`), as on Boss.
- The world-axis bbox hits across the rotated grid in `audit.txt` (e.g. S vs N water table) are false positives.
- **Fix:** none required.

**10. Site items (landscape / integrate, not this hero):**
- The N-lawn crowns hanging over the N eave at u 236–247 (world ≈ 490–500, −398…−403); run
  `uv run --project pipeline python pipeline/tree_hero_clash.py --hero scobell_house --fix`, then
  `uv run python build_landscape.py` in `pipeline/`, re-check to 0 unresolved and commit the tree fix (task notes).
- The curved path, steps and pond on the N lawn; the Skibo Dr path and stairs W of the W gable; the court paving.

## Notes for the export lane

- **Verify gate:** `hero.mjs verify scobell_house --accept-iou "<reason>"` with the reason above. Leave the roof on the
  points (median 0.199 is DSM bias).
- **Fix order:** defect 2 (needed), then 1 and 3 (imagery-backed), optionally 5 and 6, all in `src/facades.py`.
  - Re-run `facades.py` (it re-execs the massing), then `verify --accept-iou …`, `stats`, `export`, `pack`.
  - Re-run `renders/review/audit.py`: `BURIED` must stay empty.
  - Re-run `renders/review/door_probe.py`: no horizontal faces inside the N door between z 26.5 and 26.9.
  - Re-render `e_gable`, `n_lawn`, `n_door` with `multi.py … <views>` inside the render lock.
- **Budgets:** plenty of room (6.8k / 60k tris, collider 4.7k / 16k). Do not add new materials: 9 visual already
  exceed the 8-mesh cap and get regrouped.
- **Integrate:** add the `data/signs.json` style (defect 7) and run the tree-clash fix (defect 10).
- **Manifest `note`:** N face centre/E half, the N door + hood, and the E-gable ground floor are assumed.

## Fixes after review (export lane)

All fixes are in `src/facades.py`. Re-run with
`blender -b blender/scobell_house.blend --python blender/reference/scobell_house/src/facades.py`.

- **Defect 2, medium (N door ledges): fixed.** `skin()` now ports the Boss House fix: no sill, soffit or jamb reveal
  at a hole edge that is clipped by the skin's own band, so the opening continues in the next skin. `door_probe.py`
  re-run: nothing Z-facing inside u 253.35–254.45 between z 26.5 and 26.9. The only faces left are the door's own
  head frame (26.94), the brick soffit at the door head (27.02) and the hood underside (27.08). The 26.60–26.80 jambs
  are closed by the water-table box ends. `renders/fix/n_door.png` shows a clean door.
- **Defect 1, medium (E gable): fixed.** Three columns at `VR + 2.2, VR, VR − 2.2` (−594.9 / −597.1 / −599.3) on all
  three upper rows, with a ground-row window at each (the ground floor is assumed). Apex vent kept.
  `renders/fix/e_gable.png`.
- **Defect 3, medium (N face W section): fixed.** On the N face only, the singles at 228.36 / 231.46 became a pair at
  229.2 / 230.6, mirrored about UC at 248.25 / 249.65 (assumed). 234.56, 244.30 and the two centre singles are kept.
  `renders/fix/n_lawn.png` reads end pair, downspout, pair, as in Google 3D.
- **Defect 5, low (tall N ground windows): fixed.** `ground_row()` sill = `max(grade + 0.12, ROW_G_HEAD − 0.95)`, so
  every ground window is at most 0.95 m tall (N row now 25.50–26.45).
- **Defect 6, low (fire-escape mid platforms): fixed.** `MV0, MV1 = −600.1, −599.3`. The flights now run
  28.35 @ −599.3 → 29.8 @ −598.0, through the lidar flight returns (28.6 @ −599.0, 29.1 @ −598.5).
  `renders/fix/w_fe.png`.
- **Defect 4, low (N door + hood assumed): not changed.** No imagery. Recorded as assumed in the manifest `note`.
- **Defect 7, low (sign style): left for integrate.** `data/signs.json` is a shared file. Add
  `heroes.scobell_house.SIGN_1.style` `{ "font": "sans-bold", "colour": "#111111", "background": "#dbb21f",
  "align": "center" }` with a source line. The manifest `note` says so.
- **Defect 8, low (`MAT_WindowFrameGreen` matches /window/): not changed in this lane.** It needs a runtime/pack
  change (exclude `/frame/` from the glazing test); 12 heroes share the name.
- **Defect 9, low (coplanar 5 mm offsets): none required.** The new short ground windows add the same sill-over-reveal
  offset on the N stone skin (CastStone over Fieldstone).
- **Defect 10 (site): left for integrate.** Run `uv run --project pipeline python pipeline/tree_hero_clash.py --hero
  scobell_house --fix`, then `uv run python build_landscape.py` in `pipeline/`, re-check to 0 unresolved, and commit
  the tree fix.
- **UVs:** `box_uvs()` box-projects every mesh at 1 unit = 1 m (22 meshes).

**After the fixes:**
- `hero.mjs verify --accept-iou "<reason above>"`: ok. IoU tolerant 0.8479 (waived), raw IoU 0.7227, roof median
  0.199, p95 0.325, 0 model-only cells, model max z 38.62 against DSM 39.28.
- `stats`: ok. 6,776 tris, glass naming ok, shadow 38 tris, collider 4,794 tris (no collapse).
- `audit.py` (`renders/review/audit_after_fix.txt`): BURIED empty, all 3 massing volumes closed.
- `export` and `pack --glass-id`: ok. `public/models/scobell_house.glb` is 228 kB with 8 meshes / 9 primitives and
  6,764 tris. Glass ids: 238 open / 3,498 punched.
- Manifest `data/heroes/scobell_house.json`: `hideProcedural` is [] (the only other OSM building within 40 m, Welch House
  way/27591484, is a separate bar across the court). It has 3 viewpoints, 1 source and
  `lighting.floorHeight` 2.9.
