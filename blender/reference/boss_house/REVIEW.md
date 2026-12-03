# Boss House: independent fidelity review

Reviewer pass 3, 2026-12-02. I did not build this model. I reviewed it only and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification. Adapted from
  the Henderson House review; output in `audit.txt` and `lidar_only.json`.
- `multi.py`: WORKBENCH renders.
- `lidar_fit.py`: raw points against the roof planes, eaves and wall faces.
- `door_probe.py`: the faces around the E door.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `boss_house`).

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are grid G from NOTES.md (+29.4°):
`u = x cos + y sin` runs across the bar (larger u = ENE, the courtyard), and `v = −x sin + y cos` runs along it (larger
v = NNW, Margaret Morrison St). Model: `BOSS_HOUSE` in `blender/boss_house.blend`, built by `src/massing.py` and
`src/facades.py`. It has 16 mesh objects, 3,981 tris, 8 materials and 0 signs.

Evidence used:
- `hero.mjs verify boss_house` and `hero.mjs stats boss_house`, re-run. Both are identical to the facade pass.
- `audit.py`:
  - bounds of all 16 objects in grid G, with each object's bottom against the DEM;
  - massing closure: 7 volumes, 0 non-manifold edges, all with positive volume;
  - every vertical `*Glass*` face whose bottom is more than 0.15 m below the DEM 0.6 m outside it. There are none;
  - a coplanar scan across objects;
  - a re-run of verify's masks that sorts each lidar-only cell.
- Raw lidar (`src/_pts.npy`) against the model, with `lidar_fit.py`.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain):
  - `top`;
  - 8 obliques, `obl000` to `obl315`: 70 m out and 70 m up, numbered by the world heading the camera looks toward;
  - eye level: `n_street`, `n_close`, `nw`, `w_mid`, `sw`, `s_gap`, `se`, `e_court`, `e_door`, `ne`.
- Google Maps, Dec 2026. Viewed only; nothing was saved or traced.
  - Top-down, north up.
  - 3D oblique from the S at heading 330. The S gable is hidden behind the Hamerschlag House wing a few metres south.
  - 3D oblique from the WSW at heading 60: the W face and the chimney.
  - 3D oblique from over McGill at heading 240: the E face, mostly behind courtyard trees.
  - Street View, Nov 2024, pano on Margaret Morrison St at about world (513, −348), heading 160: the N gable.
  - Street View, Nov 2024, pano NW at about (496, −357), heading 140: the N gable, the W face and the stair.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof:** raw points sit +0.037 m (W slope, 3,878 pts, p5–p95 −0.05…+0.14) and +0.035 m (E slope, 4,073 pts, p5–p95 −0.03…+0.10) over the model planes, steady along the bar (+0.02…+0.06 per 5 m strip). Ridge 36.55 vs raw points p50 36.48 / p95 36.56. **Eaves:** W 265.28 vs the outermost raw points at p5 265.27. **Walls:** the outer skins sit on the outer edge of the wall-face returns on N, S and E (N −569.66 vs −569.6/−569.7; S −604.18 vs −604.2; E 277.80 vs 277.7/277.8); W is about 0.1 m proud (defect 8). Tolerant IoU 0.691 misses the gate, but every lidar-only cell is a tree, a neighbour or site structure (see Lidar metrics). |
| Massing | 5 | One gable-roofed bar with 25.5–25.8° slopes, 0.86–0.92 m overhangs, the W chimney breast with an eave notch, a brick saddle and two stacks. Google 3D (headings 60 and 330, and the top-down) shows the same: a single broad dark gable with no dormers, the chimney mid-length on the W side with a gap between its two stacks, and the white box on the ridge beside it. |
| N gable (street) | 5 | Street View matches: 3 window columns about 2 m apart on the ridge line, 3 brick rows with the top row right under the rake, the round-headed louvred vent with a brick arch under the apex, and one window row in the stone storey. The stone top falls about 1 m under the first brick sill, as modelled (24.08 vs 25.00). The real stone is rough brown-grey rubble, darker than `MAT_Fieldstone` (defect 5). |
| W face | 4 | Google 3D heading 60: the chimney breast mid-length, single + pair + pair on each half, and 3 brick rows. The NW Street View shows the stone storey rising toward the N end. No ground-row windows were placed (defect 2), and the first-floor row is dropped at the 3 southern columns, where the DEM is 24.8–25.1 at the 25.00 sill. That is plausible but unconfirmed. |
| E face (courtyard) | 3 | The columns are assumed to mirror the W face. The heading-240 3D view shows only a dark arched opening at mid-length behind trees, so the stair-hall arch is plausible, but its height and the door under it are not confirmed. The door has a visible slot defect (defect 1). |
| S gable | 3 | Not visible anywhere: the Hamerschlag wing a few metres south hides it in 3D, and there is no Street View. Rows 2 and 3 plus the vent are a fair guess for the uphill end. |
| Roofs | 5 | Dark grey shingle, light ridge cap, white gutters broken at the chimney notch, two white vent pipes near the ridge (both visible as white dots in the heading-60 3D view), the white box by the chimney, and cast-stone stack caps. |
| Ground contact | 4 | The BURIED list is empty. Every skin is buried 0.4–4.6 m. The E door step is buried 0.25 m. The water-table slot at the E door (defect 1) and junk buried geometry on the S gable (defect 6) cost one point. |
| Model quality (web) | 4 | 3,981 / 60k tris. Glass naming is ok (`MAT_GlassDark`, double-sided); opaque materials are back-face culled. SHADOW 102 / 3,000, COLLIDER 2,667 / 16,000. Massing is closed; every detail object has `cm_collide = 0`. The 8 materials are exactly the pack's 8-mesh cap (defect 9). No `SIGN_` (defect 9). Only same-material coplanar overlaps remain (defect 7). |

## Lidar metrics

`hero.mjs verify boss_house`, re-run 2026-12-02 and unchanged from the facade pass:

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.208 m | ≤ 0.15 ✘ (explained below) |
| roof_residual_p95_abs | 0.313 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.206 m | |
| iou_lidar (raw) | 0.5731 | |
| iou_lidar_tolerant | **0.691** | ≥ 0.95 gate ✘ (waiver needed), ≥ 0.97 target ✘ |
| iou_osm | 0.9056 | |
| cells lidar-only > 1 m | 262 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 36.58 / 36.62 | |

**The 0.208 roof median is the DSM's max-of-cell bias, not a geometry error.** My own raw-point check gives a median of
+0.035 to +0.037 m against the model planes (`lidar_fit.py`). The NOTES.md explanation (`src/dsmcheck.py`) holds. Do
not lift the roof.

My classification of the 262 lidar-only cells (`audit.py`). All are in the 6 m ring and none is inside OSM.

| class | cells | what it is |
|---|---|---|
| multi-return, spread > 1.5 m | 164 | tree crowns in the Boss/McGill courtyard, W of the wall and at the SE corner |
| solid > 4 m | 63 | 26 are the **two crowns off the N gable** (u 261–267 and 275–282, v −562…−568, tops 25.5–28.5). Street View confirms these as the two orange-leaved trees in front of the gable. 25 are a **flat surface 3.7–5.8 m south of the S gable** (u 264–282, v −607.7…−609.8, z 29.5–32, 4.5–6.8 m over the DEM), which is the Hamerschlag House / Commons terrace that NOTES.md names. In Google 3D, that wing stands right in front of the S gable. 7 are W crowns (u 260.8–263.3, v −574…−582). 5 are courtyard cells (the brown-roofed pavilion at u 283.6, v −602.8 and crown tops). |
| low (< 4 m) | 19 | the edges of the S terrace (11 cells at v −607.7…−608.6) and the edges of the N and W crowns |
| DSM only | 11 | interpolation under crowns |
| neighbour (Hamerschlag House outline) | 5 | Hamerschlag House |

None of these cells is Boss House structure. **The waiver reason in NOTES.md is fair.** For the export lane, a
reason with these counts:
"262 lidar-only cells, none Boss structure (renders/review/audit.py): 164 multi-return tree crowns (courtyard, W
side, SE corner); 26 + 7 + 5 solid crown/pavilion cells (the two Street-View-confirmed trees off the N gable, the
W crowns, the courtyard pavilion); 25 + 11 the Hamerschlag/Commons terrace 3.7-5.8 m south of the S gable;
5 Hamerschlag House; 11 DSM-only; 0 model-only cells".

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled, floating or buried, the massing matches lidar and Google 3D, and
the budgets pass.

### MEDIUM

**1. A 16 cm slot across the E courtyard door at the water table, with bare massing brick either side.**
- **Where:**
  - `F_Wall_E_skin` (`BOSS_HOUSE_FACADE_E`) and `F_Wall_E_detail`, at the E door: u 277.65–277.80, v −587.53…−586.03,
    door z ≈ 23.05–25.85.
  - The coping is cut over v −587.78…−585.77.
  - Render: `renders/review/e_door.png`, a dark line through the door leaves and red patches beside the jambs.
- **Evidence:** `door_probe.py`.
  - The stone skin ends at 23.92 and the brick skin starts at 24.08, and both have the door hole. Each skin closes
    its own hole there: a stone reveal soffit (normal −Z) at 23.92 and a brick reveal sill (+Z) at 24.08. Both are
    0.09–0.12 m deep and run the full 1.5 m door width, as a ledge pair across the glass.
  - `cuts_c` removes the coping 0.25 m past each jamb, so in those two strips the 23.92–24.08 band is open. The
    `M_Walls` brick shows there, 0.12–0.15 m behind the skins.
- **Fix:** in `facades.py` `long_face()` (side E):
  - Close the band over the cut span: one skin piece from 23.92 to 24.08 over s ∈ [da − 0.25, db_ + 0.25], with the
    door hole. In `MAT_Fieldstone` it simply continues the stone.
  - Or run the stone skin up to `Z_STONE + 0.08` inside that span. Either way the door hole becomes one continuous
    opening, with no horizontal reveal faces inside it.
  - Re-run `door_probe.py`: no Z-facing face should remain inside v −587.53…−586.03 at z 23.92 or 24.08.

### LOW

**2. No ground-row windows on either long face.**
- **Where:** `F_Wall_W_skin` / `F_Wall_E_skin`, the stone storey (z grade…24.0), N third of each face (v −570…−581).
  Renders `nw.png`, `w_mid.png`, `obl135.png`.
- **Evidence:**
  - The rule `ROW_G[0] > grade + 0.3` drops every long-face ground window.
  - On the W face, the northernmost column (v −573.25) misses by 5 cm: DEM 21.60 against a 21.55 threshold. The
    E-face DEM there is 22.09–22.15.
  - So 1.5–2.4 m of blank stone plinth shows along the N end of both faces.
  - The N gable has stone-row windows (Street View). Twin McGill shows ground-row windows in the stone storey of its
    long W face in the same pano (heading 160, left of frame).
  - On Boss itself the W-face foot is behind trees and the stair rail in both panos, so I could not confirm either
    way.
- **Fix:** take one more Street View look at the W-face foot, from the NW stair pano at heading 120–150. If the
  windows exist, place `ROW_G` windows at the columns where the grade is below ~22.6 (W: v −573.25, −575.4; E:
  v −573.25, −575.4, −578.9, −580.6). Raise the sill to `max(ROW_G[0], grade + 0.15)` so the glass is not buried.
  Keep `BURIED` empty in `audit.py`. If they don't exist, leave the faces as they are and note it.

**3. The S gable and E face layouts are assumed.**
- **Where:** `F_Gable_S_*`, `F_Wall_E_*`; the E stair-hall arch is at v −586.78, z 27.05–30.35, with the door under it.
- **Fix:** no change; say so in the manifest `note`. The 3D views support an arched opening at mid-length on the E
  face, but not its height.

**4. The first-floor row is dropped at the 3 southern W columns (v −594.7, −598.2, −600.3).**
- **Evidence:** the DEM is 24.8–25.1 against a 25.00 sill. This is plausible for the uphill end but unconfirmed.
- **Fix:** no change unless a view turns up.

**5. The stone storey reads smooth light grey; the real one is rough brown-grey rubble.**
- **Where:** `MAT_Fieldstone`, (0.47, 0.45, 0.42).
- **Fix:** none required. The name and colour are shared with Henderson, and changing the colour would split the
  runtime material. Only revisit this if both heroes are retuned together.

**6. Buried, inverted-band junk on the S gable.**
- **Where:** `F_Gable_S_skin` has one `MAT_Fieldstone` face at z 23.92–24.58, because `zg` (24.58) is above
  `Z_STONE − 0.08`. `F_Gable_S_detail` has the full water-table box at 23.92–24.08. Both are 0.5–1.2 m under the 25.1
  grade, so they are invisible, but they feed the collider.
- **Fix:** in `gable()`, skip the stone skin and the coping when `zg >= Z_STONE - 0.08`.

**7. Same-material coplanar overlaps (no visible flicker expected).**
- `M_Chimney_Saddle` (top 35.30) overlaps both stacks (bottom 35.25) on their side faces at v −584.60 and −588.95.
- `M_Chimney_Breast` (top 33.38) and `M_Chimney_Saddle` (bottom 33.28) share the u 265.85 face.
- At the SW corner (u 265.98, v −603.63, z 29.25), a `F_Wall_W_detail` downspout face meets the `F_Roof_detail`
  downspout offset (`MAT_MullionDark`).
- **Fix:** optional. Abut instead of overlapping: saddle 33.38 → 35.25, stacks from 35.25.
- The water-table corner hits at 24.08 in `audit.txt` are false positives of the world-axis bounding-box test on a
  29.4° grid, as on Henderson.

**8. The W brick skin is about 0.1 m proud of the lidar wall face.**
- **Where:** `F_Wall_W_skin`, outer face u 266.00–266.03. The wall-face returns span 266.1–266.5, with the outer edge
  at 266.1–266.2. The other three faces sit on their outer edge.
- **Fix:** none required; this is within the scatter of the returns.

**9. No sign, and the materials are at the pack cap.**
- No lettering was readable in any view. If the export lane finds a name plaque, add `SIGN_1` (≤ 48 tris,
  `cm_collide = 0`) with the real wording.
- Use an existing material (e.g. `MAT_CastStone`) for any addition: 8 materials already make 8 meshes, the
  `model-pack.mjs` limit.

**10. Site items (landscape, not this hero):**
- The two trees off the N gable (u 261–267 and 275–282, v −562…−568).
- The W-side crowns (u 258–263, v −572…−582).
- The courtyard trees and the brown-roofed pavilion.
- The long stair and rail W/NW of the building.
- The stairs either side of the N gable.
- `tree_hero_clash.py --hero boss_house --fix` at integration (from the task notes).

## Notes for the export lane

- **Verify gate:** run `hero.mjs verify boss_house --accept-iou "<reason>"` with the reason above. The 0.208 roof
  median is the DSM max-of-cell bias; leave the roof on the points.
- **Fix order:** defect 1 (needed), then 6 and optionally 2 / 7, all in `facades.py` and `massing.py`.
  - Re-run `facades.py` (it re-execs the massing), then `verify --accept-iou …`, `stats`, `export` and `pack`.
  - Re-run `renders/review/audit.py`: `BURIED` must stay empty.
  - Re-run `renders/review/door_probe.py`: no horizontal faces inside the door opening.
  - Re-render `e_door` with `multi.py … e_door` inside the render lock.
- **Budgets:** plenty of room (4.0k / 60k tris, collider 2.7k / 16k). Do not add a 9th material.
- **Integrate (task notes):** after integration, run
  `uv run --project pipeline python pipeline/tree_hero_clash.py --hero boss_house --fix`. Then run
  `uv run python build_landscape.py` in `pipeline/`, re-check to 0 unresolved, and commit the tree fix.
- **Manifest `sources`:** the three published links in NOTES.md.

## Fixes after review (export lane)

All fixes are in `src/facades.py`. Re-run with `blender -b blender/boss_house.blend --python blender/reference/boss_house/src/facades.py`.

- **Defect 1, medium (E courtyard door slot): fixed.**
  - `skin()` no longer adds a sill, soffit or jamb reveal at an edge where a hole is clipped by the skin's own band.
    The opening continues in the next skin.
  - On the E face, over the water-table cut [da − 0.25, db + 0.25], the stone skin runs up to Z_STONE + 0.08
    (24.08), the brick skin's foot. A 3 cm `MAT_Fieldstone` cap closes the step to the brick skin either side of the
    door.
  - The door is now one opening with continuous jambs. `door_probe.py` finds no horizontal face inside the opening;
    the only ones left are the two caps outside the jambs, at v −587.78…−587.52 and −586.03…−585.77, z 24.08.
  - `renders/fix/e_door.png` (made under the render lock) shows no red strips and no line across the door.
- **Defect 6, low (S gable buried junk): fixed.** `gable()` skips the stone skin and the water table when
  zg ≥ Z_STONE − 0.08. The S-gable water-table overlaps are gone from the audit (`renders/review/audit_after_fix.txt`),
  and the collider went from 2,667 to 2,659 tris.
- **Defect 2, low (ground-row windows on the long faces): not changed.** Settling it needs a Street View look from the
  NW stair, and both panos so far hide the wall foot behind trees. This is recorded in the manifest note.
- **Defect 7, low (same-material coplanar chimney overlaps): not changed.** They are internal or same-colour, so
  nothing flickers. Moving the saddle bottom up to the breast top would open a gap under the saddle inside the eave
  notch.
- **Defects 3, 4, 5, 8 and 9:** no model change, as the review recommends. Defects 3 and 9 are recorded in the
  manifest note.
- **Defect 10 (site):** left for the integrate step: `tree_hero_clash.py --hero boss_house --fix`, then
  `build_landscape.py`.
- **UVs:** `box_uvs()` box-projects every mesh at 1 unit = 1 m (16 meshes).

**After the fixes:**
- `hero.mjs verify --accept-iou "<reason above>"`: ok. IoU tolerant 0.691 (waived), roof median 0.208, p95 0.313,
  0 model-only cells, model max z 36.58 against DSM 36.62.
- `stats`: ok. 3,973 tris, 8 materials, glass naming ok, shadow 102 tris, collider 2,659 tris.
- `audit.py`: BURIED empty, all 7 massing volumes closed.
- `export` and `pack --glass-id`: ok. `public/models/boss_house.glb` is 136.7 kB with 8 meshes / 8 primitives and
  3,973 tris. Glass ids: 0 open / 161 punched.
- Manifest `data/heroes/boss_house.json`: `hideProcedural` is [] (no other OSM way overlaps; McGill
  way/27591456 is a separate building 24 m away). It has 3 viewpoints, 3 sources and `lighting.floorHeight` 3.2.
