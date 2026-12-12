# Pittsburgh Athletic Association: independent fidelity review

Reviewer pass 3, 2026-12-12. I did not build this model. I reviewed it and changed nothing in it: every probe and
render ran from read-only scripts in Blender `-b` with no `save_mainfile`. Scripts in `renders/review/`:
- `audit.py`: object audit, massing closure, buried-glass check, coplanar scan, lidar-only classification, and walk
  profiles (collider top surface vs DEM) to each door. Adapted from the Boss House review. Output in `audit.txt` and
  `lidar_only.json`.
- `multi.py`: WORKBENCH renders, with backface culling on as in the runtime.
- `probe2.py`: triangles per material, and rays at the belt frieze, to check that `SIGN_1` is the first surface hit.

The renders and the one Chrome session each held a `render-lock.mjs` slot (owner `pittsburgh_athletic_association`).
I re-ran `hero.mjs verify` with the waiver reason given under Lidar metrics, so `hero/verify.json` now carries that
reason.

Frame: X = east, Y = north, Z = NAVD88 − 272 m. Plan numbers (u, v) are in grid G from NOTES.md (+43.45°). u runs along
Fifth Ave toward Lytton Ave, and v runs across the block toward the Oaklander Hotel. The model is
`PITTSBURGH_ATHLETIC_ASSOCIATION` in `blender/pittsburgh_athletic_association.blend`, built by `src/massing.py` and
`src/facades.py`. It has 31 mesh objects, 54,640 tris, 9 materials and 1 sign.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run. Both match the facade pass.
- `audit.py`:
  - every object's bounds in G, with each object's bottom measured against the DEM;
  - massing closure: 23 volumes, 0 non-manifold edges, all with positive volume;
  - every vertical `*Glass*` face whose bottom is more than 0.15 m below the DEM 0.6 m outside it. **There are none**;
  - a coplanar scan across objects;
  - the lidar-only cells, re-classified;
  - walk profiles at the three doors.
- Raw lidar (`src/_pts.npy`) through `src/grid.py`, to check the roof-deck residual clusters.
- WORKBENCH renders in `renders/review/` (REF hidden except the terrain):
  - `top`;
  - 8 obliques, `obl000` to `obl315`: 90 m out and 85 m up, numbered by the world heading the camera looks toward;
  - eye level: `fifth_far`, `fifth`, `door`, `stair`, `fifth_ne`, `corner_s`, `bigelow`, `bigelow_door`, `lytton`,
    `lytton_door`, `lytton_n`, `corner_e`, `back`, `frieze`.
- Google Maps, Dec 2026. Viewed only; nothing was saved or traced.
  - Street View, Oct 2024: pano on Fifth Ave across from the main door, at about world (−746.6, −31.6), heading 316.
  - Street View, Nov 2024: pano on Bigelow Blvd at about (−800, −38), heading 50. It shows the whole SW face, the terrace,
    the ramp and the corner steps.
  - Street View, Sep 2022: pano at the Lytton/Fifth corner at about (−735, 15), heading 230. It shows the whole NE
    face, the side door, the canopy and the balustrade.
  - Google 3D oblique from over Fifth Ave at heading 316, tilt 55: the roof, the deck, the penthouse and the
    skylights.

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | **Roof:** median residual 0.12 m and p95 0.47 m, with 0 model-only cells; max z 41.9 against a DSM max of 41.91. **Residual clusters:** the worst cells sit on the deck at 33.9. Raw p90 there shows deck clutter at 34.1–35.2 (u −570..−567, v 518–522) and DSM smear across the 1 m gap between units A and B (v 522–523, where the raw points are 34.0). The 41.25 cell at (−562.4, 525.9) is the edge of the `M_PH_FrontE` head, where the raw p90 is 36.8, so the model is right there. **Walls and eaves:** on the measured lines. **IoU:** tolerant IoU 0.9317 misses the 0.95 gate, but no lidar-only cell is building structure (see Lidar metrics). |
| Massing | 4 | **Matches Google 3D:** the hip with red tile on all four sides, the sunken pale deck behind the front ridge, the cream penthouse and stair heads, the side tiers, the rear wing, and the rear light slots. **Differs:** three items on the deck. Google 3D shows two dark glazed ridge skylights at the west end of the deck, modelled as `MAT_MetalPanel` boxes `M_RoofUnit_C`/`C2`/`D`. It shows a third glazed skylight at the east end, which is not modelled (defect 5). |
| Fifth Ave (SE) face | 5 | **Matches Street View Oct 2024 bay for bay:** 11 bays and 12 column pairs. The lower order has smooth Corinthian shafts on pedestals at the arched-window sills. Floor 2 has balconettes. The belt entablature carries the inscription, and the upper order frames paired F3/F4 windows. The attic frieze has square windows and garland panels, under the deep modillion cornice. The arched centre door has its cartouche, bronze leaves and fanlight. The planter walls run along the whole front. |
| Bigelow (SW) face | 4 | **Matches Street View Nov 2024:** 5 bays, with the side door in the 2nd bay from the back (dark glazed door, wall lantern). Floor 2 has balconettes, and the upper order and attic match. **Differs:** the landing is buried (defect 2). The raised terrace, its retaining wall, the ramp from the NW end and the steps with a gate at the Fifth corner are not in the model; they belong to the landscape lane (see the hand-off notes). |
| Lytton (NE) face | 5 | **Matches Street View Sep 2022:** 5 bays, with the door in the 2nd bay from Fifth. The door has a dark metal canopy, a lantern either side, and a stone balustrade across the landing front. The open end is at the north, where the sidewalk is higher. |
| Back (NW) | 3 | Left as massing, as NOTES.md says. The back of the main block hides behind the Oaklander podium. The rear wing (`M_RearWing`, to 36.1) shows about 16 m of blank cream wall above the podium (z 18–20) in `obl135` and `obl180`, and from the Bigelow and Lytton obliques (defect 6). |
| Roofs | 4 | Ridge rolls on the 4 hips, coping on the ridge curb, a crown lip on the cornice, and penthouse punched windows. The deck skylights are missing or have the wrong material (defect 5). |
| Ground contact | 4 | **Base:** every skin is buried 0.3–1.8 m and the BURIED list is empty. **Main stair:** its foot sits 0.12 m over the sidewalk. **Lytton landing:** 0.13–0.24 m over the DEM on its open sides. **Bigelow landing:** 0.04–0.14 m *under* the DEM, and the door threshold is 0.09–0.13 m under grade (defect 2). |
| Entrances & street | 4 | **Main door:** 8 risers of 0.174 m (collider walk at u −563.78: 6.435 → 7.65 in equal steps). The landing reaches the door, and the centre rail is `cm_collide 0`, so nothing blocks the walk. **Lytton door:** the collider gives a 0.13 m step up from the east and about 0.2 m from the north. **Bigelow door:** flat, but the landing is buried. **Service door:** none is visible from any street. **What costs a point:** the Lytton balustrade has no collider (defect 4), and the stair proportions and outer handrails differ from Street View (defect 3). |
| Model quality (web) | 4 | **Within budget:** 54,640 / 60k tris; SHADOW 368 / 3,000; COLLIDER 11,780 / 16,000. **Clean:** glass naming is ok (`MAT_Glass`, double-sided; opaque materials are culled). The massing is closed, every detail collection is `cm_collide 0`, and `SIGN_1` carries `text` and is the first surface hit along the whole frieze (`probe2.py`). Coplanar pairs are hidden faces only: skin and trim tops at 28.4 under the cornice slab, sash and glass bottoms on sills, and back faces on the massing plane. **The problem:** 9 materials give 9 primitives, which is over the 8 main-pass draws (defect 1). |

## Lidar metrics

`hero.mjs verify pittsburgh_athletic_association --accept-iou "..."`, re-run 2026-12-12. The numbers are unchanged
from the facade pass.

| Metric | Value | Target |
|---|---|---|
| roof_residual_median_abs | 0.12 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.47 m | ≤ 1.0 ✔ |
| iou_lidar (raw) | 0.8416 | |
| iou_lidar_tolerant | **0.9317** | ≥ 0.95 gate ✘ (waived), ≥ 0.97 target ✘ |
| iou_osm | 0.9207 | |
| cells lidar-only > 1 m | 160 | see below |
| cells model-only > 1 m | 0 | ✔ |
| model_max_z / dsm_max | 41.90 / 41.91 | |

My classification of the 160 lidar-only cells (`audit.py`). All of them are in the 6 m ring and none is inside OSM.

| class | cells | what it is |
|---|---|---|
| neighbour: Oaklander Hotel | 70 | podium and porte-cochère |
| solid > 4 m | 19 | the Oaklander podium edge (z 15–22) just behind the back wall at v 542.6–545.4 |
| multi-return | 42 | street-tree crowns on Fifth, Lytton and Bigelow |
| low (2.6–3.8 m) | 20 | 15 at the NW end of the Bigelow terrace (u −596..−601, v 532–543: the railings, the ramp and the bus shelter). The other 5 are Fifth Ave lamp standards and hedges (u −570..−585, v 504–508) and one Lytton cell. |
| DSM only | 9 | interpolation |

**The waiver is fair.** The reason now stored in `verify.json`, for the export lane to reuse:
"160 lidar-only cells, none PAA structure (renders/review/audit.py): 89 Oaklander Hotel podium (70 inside its outline,
19 solid 15-22 m at v 542.6-545.4 behind the back wall); 42 multi-return street-tree crowns on Fifth, Lytton and Bigelow;
20 low (2.6-3.8 m) cells: the Bigelow terrace railing/ramp at its NW end and Fifth Ave lamp standards/hedges; 9 DSM-only;
0 model-only cells".

## Prioritized defects

There are no HIGH defects. Nothing is mis-scaled or floating, the massing matches lidar and Google 3D, all three street
faces match Street View bay for bay, and every budget passes `hero.mjs stats`.

### MEDIUM

**1. 9 materials give 9 visual primitives, over the runtime's 8 main-pass draws.**
- **Where:** `MAT_TrimWhite` has 184 tris: the 4 lamp globes on the Fifth cheek blocks and the 2 Lytton lanterns,
  all in `_TRIM_DETAIL`.
- **Evidence:**
  - `stats.json` lists 9 materials.
  - `model-pack.mjs regroup()` keeps meshes ≤ 8 by putting `MAT_RoofMembrane` and `MAT_RoofTileRed` into one shared
    "opaque" mesh. That mesh still has two primitives, so there are 9 draws.
  - SKILL.md says materials are never merged, and Boss House sat exactly at 8.
- **Fix:** in `facades.py`, build the globes and lanterns with `MAT_PaintedMasonry` (0.84, 0.81, 0.74) instead of
  `MAT_TrimWhite` (0.86, 0.85, 0.81). The two colours are nearly the same. Drop `MAT_TrimWhite`, then re-run
  `hero.mjs stats`, which should report 8 materials.

**2. The Bigelow side-door landing and the door threshold are buried under the terrain.**
- **Where:** the landing box in `PITTSBURGH_ATHLETIC_ASSOCIATION_FACADE_SW`, built in `facades.py` under "Bigelow
  Blvd". It covers u −596.3..−593.0 and v 527.7..532.9 and has its top at `FL` = 7.65. The door is in the same object
  at v 530.30 (world (−795.2, −22.8)).
- **Evidence:**
  - The `audit.py` walks `bigelow_landing_along` and `bigelow_door_centre` read the DEM at 7.61–7.79 over the landing
    (max 7.79 at u −594.5, v 528.6) and at 7.74–7.78 at the wall line.
  - In `renders/review/bigelow_door.png` the landing is hidden except for a stray wedge at its outer edge. The
    terrain cuts across the foot of the door leaves.
- **Fix:**
  - In `facades.py`, compute `g_b` as the **max** grade over the landing (not the min) and put the Bigelow sill at
    `g_b + 0.03` (≈ 7.82). Use it for both `DOORS["SW"]` and the landing top.
  - Alternatively, keep 7.65 only if the landscape lane re-grades the terrace to 7.65 in this pass. Today the
    runtime terrain is the DEM.
  - Then re-run the walk: the landing must be 0–0.05 m over the DEM everywhere.

### LOW

**3. The Fifth Ave stair proportions and rails differ from Street View (Oct 2024, head-on).**
- **Where:** in `_FACADE_SE`, the stair treads and cheek blocks; in `_TRIM_DETAIL`, the lamp standards and the
  centre rail. The stair spans u −570.8..−556.8 and v 507.04..510.55.
- **What Street View shows:**
  - The upper flight between the cheek blocks is about 3.3 m wide (modelled 4.4 m, `NARROW` 2.2).
  - Each cheek block is about one bay wide, about 3.3 m (modelled 4.8 m, from s ±2.2 to ±7.0).
  - The wide lower flight runs to about ±8–9 m (modelled ±7.0, `WIDE`), and it has an **iron handrail at each outer
    end**. Only the centre rail is modelled.
  - The outer pair of lamp standards stands at the ends of the wide flight, about ±10 m from the centre (modelled
    ±6.55, on the cheeks).
  - The riser count looks like 10–11 (5–6 upper, about 5 lower) against 8 modelled. The lidar total rise of 1.39 m
    holds either way, so re-count from a closer pano before changing `N_R`.
- **Fix:**
  - Set `NARROW` to about 1.65 and end the cheek blocks at about ±4.95.
  - Set `WIDE` to about 8.5, shorten the planters to match, and move the outer lamps onto the planter ends.
  - Add two outer handrails (`cm_collide 0`) on the wide flight.
  - If the re-count confirms 10 risers, they are 0.139 m each.

**4. The Lytton balustrade has no collider, so the player walks through it.**
- **Where:** in `_TRIM_DETAIL` (`cm_collide 0`):
  - the front run at u ≈ −532.97 over v 517.6..520.8;
  - the south run at v ≈ 517.6 over u −534.85..−532.85;
  - the end posts.
- **Evidence:** at u −532.7 on the door line, the `lytton_door_centre` walk gives a visual top of 9.57 but a
  collider top of 8.62. The south side drops 0.66 m to grade (7.96).
- **Fix:** add one plain stone box per run to `_FACADE_NE`, 0.25 m thick and from `LYT_SILL` to `LYT_SILL + BAL`.
  Keep the balusters as detail. Access stays through the open north end of the landing (step 0.17–0.24 m) and the
  0.8 m gap at the NE corner, which is how Street View shows it.

**5. The roof-deck skylights are modelled as metal boxes, and the east one is missing.**
- **Where:** `M_RoofUnit_C` (u −575.6..−570.4, v 519.4..524.3, top 35.9) and `M_RoofUnit_C2`/`D`, in `massing.py`.
  The east skylight is not in the model, at about u −545.0..−543.0, v 519.0..525.5.
- **Evidence:**
  - Google 3D at heading 316 shows two dark glazed ridge skylights at the west end of the deck and one glazed
    skylight at its east end. The grated HVAC units (`M_RoofUnit_A`/`B`) sit between them.
  - At the east spot the lidar has **no returns** in most 0.5 m cells, which is typical of glass, and frame returns at
    34.1–34.8.
- **Fix:**
  - Give the west skylight volumes a pitched `MAT_Glass` top in `_ROOFS` or `_ROOF_DETAIL`, keeping the massing
    heights.
  - Add a low glazed hip, about 0.8 m over the 33.9 deck, at the east spot.
  - Reuse `MAT_Glass` so the material count stays down.

**6. The rear wing's NW wall is a 29 m blank cream face.**
- **Where:** `M_RearWing`, u −580.2..−548.6, back wall at v 542.9, from about 6.75 to 36.1.
- **Evidence:** the wall above the Oaklander podium (z 18–20) shows in `obl135`, `obl180` and the Bigelow and Lytton
  obliques. It is not confirmed whether the real wall has windows; no street pano sees it squarely.
- **Fix:** if a Google 3D view from the north (heading 135–180) shows window rows, add punched windows like the
  penthouse ones (`MAT_Glass` in `_ROOFS`) above z 20. Otherwise leave it.

**7. The inscription spelling and its style hand-off.**
- **Where:** `SIGN_1`, `text` "PITTSBVRGH ATHLETIC ASSOCIATION FOVNDED ANNO DOMINI MCMVIII".
- **Evidence:** the Oct 2024 head-on pano resolves "…RGH ATHLETIC ASSOCIATION FO?NDED ANNO DOMINI M…". It cannot
  settle U against V.
- **Fix:** no model change. The integrator must add the `data/signs.json` style that NOTES.md suggests (font `roman`,
  effect `carved`, wide tracking), because a lane may not edit that file.

## Landscape hand-off (confirmed in Street View Nov 2024, Bigelow)

These are not model defects; they belong in the landscape spec for this block.
- A stone retaining wall about 1.5–2 m high along Bigelow Blvd, with a hedge bed and young trees along its foot.
- The raised terrace behind it, at about 7.65.
- A ramp with metal railings along the SW wall, from the higher sidewalk at the NW end up to the side door.
- A flight of steps with an iron gate at the Fifth/Bigelow corner (about u −601..−598, v 508–512).
- Lamp posts on the terrace.

## Fixes after review (export pass)

All in `src/facades.py` (re-runnable; it re-runs massing.py in-process). The pre-fix copy is `src/facades_preexport.py.bak`.

- **9 materials (medium), fixed.** The lamp globes and Lytton lanterns use `MAT_PaintedMasonry`, and `MAT_TrimWhite` is gone (the unused datablock is removed on run). Stats show 8 materials, and the pack has 8 meshes / 8 primitives.
- **Bigelow side-door landing buried (medium), fixed.** The sill and landing top are now `max(DEM over the 5.2 x 3.0 m landing) + 0.03` = 7.856, for `DOORS['SW']` and the landing box. The DEM under the landing is 7.51-7.83, so the top is 0.03-0.34 m above it (0.06-0.24 m along the walk line at u -594.5). The walk from Bigelow steps 0.16 m onto the landing and stops at the door.
- **Fifth Ave stair proportions (low), fixed.** NARROW is 1.65 and the cheek blocks run ±1.65 to ±4.95. WIDE is 8.5, and between the cheek ends and ±8.5 there is a low planter on the top wide tread. The outer planters are shortened to start at ±8.5. The outer lamp standards stand on the planter ends at ±9.5, and there are two outer handrails at ±8.2 (detail). N_R is still 8; a closer pano is needed before changing it. Risers are 0.176 (the foot grade is now sampled over ±8.2, min 6.24).
- **Lytton balustrade had no collider (low), fixed.** The rails, balusters and end posts moved from `_TRIM_DETAIL` to `_FACADE_NE`, so they collide. The 0.14 m gaps between balusters are narrower than the player, so they look unchanged. The walk at the door line now stops at the rail (9.57); the north end stays open. Collider 11,780 → 12,124 tris.
- **Skylights (low), fixed.** Glazed ridge tops (`MAT_Glass`, +0.35 m) sit over M_RoofUnit_C and M_RoofUnit_D, with no massing height changes. The east skylight is new: a `MAT_MetalPanel` curb to 34.2 plus a glass hip to 34.7 at u -545..-543, v 519..525.5. No new material.
- **UVs.** The massing volumes had no UV layer. facades.py now gives them world-space box UVs (1 unit = 1 m), so every mesh has `UVMap`.
- **Not changed:** the rear-wing NW wall (would need a Google 3D check from the north, so it stays as is) and the inscription spelling. The signs.json style is noted in the manifest `note` for the integrator.

**Verify after fixes:** `iou_lidar_tolerant` 0.9313 (waived), roof median 0.125, p95 0.47, model-only 0, max z 41.9 / 41.91. There are 161 lidar-only cells (was 160). The extra one is a multi-return return 2.9 m above the stair foot at u -557, v 507; the tolerance around the old cheek-end lamp used to absorb it. See `renders/export/audit.txt` and `lidar_only.json` (the review audit re-run into its own folder). The waiver reason was updated to match.
**Stats / pack:** 54,736 tris, 8 materials, shadow 368, collider 12,124 (not collapsed), 1,304 kB, pack ok.
