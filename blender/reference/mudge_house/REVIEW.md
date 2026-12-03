# Mudge House: review

Pass 3, 2026-12-02, resumed run. An earlier reviewer agent started the audit (`renders/review/audit.py` →
`audit.txt`, `lidar_only.json`) and the review renders (`renders/review/multi.py` → `top`, `obl000`…`obl315` and
twelve eye-level views) but never wrote this file. The fix/export lane (the same lane that built the model) finished the
review. The model was built in this lane, so the review is not fully independent. To make up for that, every
judgement below rests on Street View evidence that the massing and facade passes never had, because Chrome froze during
both of them. Every render and the Chrome session held a `render-lock.mjs` slot (owner `mudge_house`).

Model: `MUDGE_HOUSE` in `blender/mudge_house.blend`, built by `src/massing.py` + `src/facades.py`. It is one hero
for three OSM ways: A `way/27591703` (mansion), B `way/27591706` (north tower), C `way/27591702` (south tower).
Frame: X = east, Y = north, Z = NAVD88 − 272 m. G / GB grids as in NOTES.md §2.

Evidence:
- `hero.mjs verify mudge_house`, `hero.mjs stats mudge_house` (re-run).
- `renders/review/audit.txt`:
  - 117 objects, every massing volume closed (0 non-manifold edges, positive volume)
  - doors against the DEM: all 9 door thresholds sit 0.08–0.5 m over the local grade. The porch door is 0.5 m up, and
    its steps make up the difference.
  - a coplanar scan
  - the lidar-only cell classes
- WORKBENCH renders in `renders/review/` (before the fixes) and `renders/review/fixed/` (after: `ne_corner`, `se_corner`,
  `n_fifth`, `porch`, `court_n`).
- Google Street View (viewed only; nothing saved or traced):
  - Sep 2023, Morewood Ave at the A front (looking W, mostly behind street trees)
  - Sep 2023, Morewood Ave S of A (993 Morewood, looking WNW at C's E end and A's S / E faces)
  - Sep 2023, Fifth x Morewood (929 Morewood, looking SW at A's N and E faces)
  - Sep 2026, Fifth Ave at 4970 (looking SW at B's NE corner)
  - Sep 2026, Fifth Ave at 4905 and 4920 (looking S at B's N face behind a tree row)
  - Devonshire Rd: the private houses there hide the W ends.
  - Morewood Pl: no Street View coverage (only a user photosphere at Stever House).

## Scorecard (1–5), before → after fixes

| Area | Before | After | Justification |
|---|---|---|---|
| Scale & placement | 5 | 5 | Roof median \|r\| 0.03 m, p95 0.13, 0 model-only cells, model max 26.55 vs DSM 26.57. The tolerant IoU of 0.773 is all trees (see Lidar). |
| Massing | 4 | 4 | Street View confirms the plan: the bows, the porch, the stacks at both ends, the gap between C and A, and B's E end. Still unverified: the vestibule, and the flat 13.0–13.8 surface W of B (Devonshire side is hidden). |
| A facades | 3 | 4 | The E front's 3 + bows + 2 + bows + 3 bays, the attic storey, the belt courses and the ashlar all match. Before the fix the S and N ends were wrong: a blank full-height chimney breast with one window column on each side, where the real ends have four window columns on every floor (defect 2). |
| B / C facades | 2 | 4 | Material was wrong: buff brick, where the towers are pale limestone ashlar like the mansion (defect 1). Window rhythm was wrong: uniform tall windows, where Street View shows alternating wide 3-light and narrow windows ~1.15 m tall, small garden-level windows and a string course (defect 3). C's Morewood end is a blank wall, not an entrance (defect 4). |
| Roofs | 4 | 4 | The hip, stacks, roof boxes and the B / C membranes with units come from the lidar. The roof covering (tile or metal) cannot be seen from the street and is not resolved. |
| Ground contact | 5 | 5 | No buried or floating doors. The skins run 0.4–1.6 m below grade. |
| Model quality | 4 | 4 | 26,984 tris (was 31,796), 7 materials (was 8), SHADOW 492 and COLLIDER 12,632 tris, all within budget. The coplanar pairs are sill tops on reveal floors and surround tops on reveal ceilings, all stone on stone after fix 1, so they don't show. Box UVs on all 117 meshes. No signs. |

## Lidar metrics (`hero.mjs verify`)

| metric | value | target |
|---|---|---|
| iou_lidar_tolerant | 0.773 | ≥ 0.97 (gate 0.95: waived) |
| roof_residual_median_abs | 0.03 m | ≤ 0.15 |
| roof_residual_p95_abs | 0.13 m | ≤ 1.0 |
| cells_model_only_beyond_1m | 0 | 0 |

Waiver (`--accept-iou`): 668 lidar-only cells. In `renders/review/lidar_only.json`, 424 are multi-return tree cells,
6 are crowns above the DSM roof max, and 73 are < 4 m (hedges, DSM smear). The 136 "solid > 4 m" cells sit in the tree
groups that NOTES §1 checks one by one:
- the courtyard tree (z 32–34, 22 m over grade)
- the tree rows on Fifth Ave and S of C
- the cluster N of A
- the Morewood street trees

Street View shows all of these trees: a dense row along Fifth Ave in front of B, a canopy over the Morewood front, and
the large courtyard crown. Without them the tolerant IoU is 0.958. Not explained: the flat 13.0–13.8 surface W of B
(x 182–188, y 227–239). It was not visible from any street.

## Defects (priority order)

| # | Severity | What | Where | Fix |
|---|---|---|---|---|
| 1 | high | B and C walls are `MAT_BuffBrick`, but Street View (Fifth Ave at B's NE corner, Morewood Ave at C's E end) shows pale limestone / cast-stone ashlar in big coursed blocks, the same colour as the mansion. | `M_B`, `M_C`, every `F_B_*` / `F_C_*` skin | Use `MAT_Stone` for the tower walls (massing + skins) and drop `MAT_BuffBrick`. |
| 2 | high | A's S and N ends had a blank full-height chimney breast with one window column on each side. Street View (Fifth x Morewood) shows four window columns across the N end on all three floors, with the three stacks over the W half rising from the cornice. The floor-2 windows have wrought-iron Juliet rails. The S end (seen from Morewood S) is the same. | `F_A_S_*`, `F_A_N_*` (G v 183.15 / 224.2) | Four evenly spaced window columns per end. Remove the breast below the eave (the lidar breast above the cornice stays). Juliet rails on the N end, floor 2. |
| 3 | medium | B / C long faces have one 0.94 × 2.10 m "floor to ceiling" window every 1.55 m and no garden-level openings. Street View on B's N face shows wide 3-light windows (~1.8 m) alternating with narrow single windows (~0.55 m), ~1.15 m tall (sill ~0.75 m over the floor), a row of small windows just over grade on the garden level, and a string course above it. | `F_B_N/S_*`, `F_C_N/S_*` | `tower_face` gets the alternating module (wide 1.80, narrow 0.55, gaps 0.60), sill / head 0.75 / 1.90 over the floor, 0.9 × 0.5 garden-level windows under the wide columns where the level is above grade, and a string course. |
| 4 | medium | C's E end (Morewood Ave) is a blank ashlar wall in Street View. The model had a window column and a glazed entrance door with a canopy (world ≈ 233.9, 184.5). The recessed NE notch face next to it shows no windows either. | `F_C_E_*`, `F_C_NotchE_*` | Blank walls. |
| 5 | low | B's E end: Street View shows one narrow window column and a louvre at the top. The model had one 0.94 m tall window column. | `F_B_E_*` | One narrow column + a dark louvre panel under the coping. |
| 6 | low | The porch roof carries a wrought-iron balcony rail (Fifth x Morewood and Morewood views), not stone balusters. The door seems to sit between columns. The model's porch is an enclosed stone box. | `F_A_Porch*_detail` | Balusters and rail become thin `MAT_DarkBronze` bars (posts stay stone). The column / enclosed question stays open: the street trees hide the porch. |
| 7 | low | A's window frames look dark in Street View, where the model has white sashes. | `F_A_*_detail` (`MAT_WhiteSteel`) | Not changed. The trees and the distance make the frame colour uncertain, and the frames are small at runtime. |
| 8 | low | The flat 13.0–13.8 surface W of B and the vestibule `M_Vestibule` are still unverified. | x 182–188, y 227–239; world ≈ (228, 195) | No street view reaches them. Left as is. |
| 9 | low | Coplanar trim faces (sill tops / surround tops on reveal floors / ceilings). | many `*_detail` vs `*_skin` | All stone on stone after fix 1, so invisible. Left as is. |

## Fixes after review

Fixed in this lane, scripted and re-runnable: `src/massing.py` (B / C wall material) and `src/facades.py`
(`BRICK = STONE`, the new `t_window` / `tower_cols` / `tower_face`, the A ends with `juliet`, the porch rail, and the C
end and C notch blank). The previous scripts are in the lane scratchpad only. Rebuild with
`blender -b blender/mudge_house.blend --python blender/reference/mudge_house/src/facades.py`.

- Defect 1: B / C walls and massing are `MAT_Stone`. `MAT_BuffBrick` is gone, leaving 7 materials and 7 packed primitives.
- Defect 2: four window columns on both A ends, with no breast below the eave. Juliet rails on the N end, floor 2.
- Defect 3: alternating wide / narrow windows on the tower long faces, garden-level windows and a string course.
- Defect 4: C's Morewood end and C's E notch face are blank.
- Defect 5: B's E end has a narrow column and a louvre.
- Defect 6: iron balcony rail on the porch.
- Defects 7–9: not changed (see table).

After the fixes, `hero.mjs verify mudge_house --accept-iou …` gives: tolerant IoU 0.7734, roof median 0.03, p95 0.13,
0 model-only cells, gate ok with the waiver. `hero.mjs stats` gives 26,984 tris, 7 materials, SHADOW 492 / 3,000,
COLLIDER 12,632 / 16,000, ok. `hero.mjs export` and `hero.mjs pack mudge_house --glass-id` produced
`public/models/mudge_house.glb`: 690.2 kB, 7 meshes / 7 primitives, 26,984 tris, `pack.json` ok. Manifest
`data/heroes/mudge_house.json`: `hideProcedural` way/27591706 and way/27591702, three viewpoints, two sources.

---

# Independent review (pass 3, second reviewer, 2026-12-02 22:35)

This review comes from an agent that took part in neither the build nor the fixes. It judges the model as it is now
(after the fixes above). Nothing in the .blend was changed.

Evidence:
- `hero.mjs verify mudge_house` and `hero.mjs stats mudge_house`, re-run. The numbers are identical to the ones above.
  `verify.json` was re-written with the same `--accept-iou` reason, so the waiver is still in place.
- A fresh WORKBENCH set of the post-fix model: `renders/review/indep/` (top, `obl000`…`obl315`, 12 eye-level views,
  same cameras as `multi.py`), rendered under `render-lock.mjs`.
- Google Maps, viewed only (nothing saved or traced), in a Chrome session under the lock:
  - place photo of the Morewood entrance, Oct 2021
  - courtyard photo from the terrace on A's W side looking W, Aug 2019
  - Morewood Ave sidewalk photo looking NW at A's S end and E front, Aug 2019
  - courtyard garden photo, Aug 2022
  - Street View, Fifth Ave at 4905 (Sep 2026), looking S at B's N face
- Google 3D tiles did not load (the machine was under load), so roof covering is still from the lidar and the earlier
  notes.

## Scorecard (1–5), current model

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median \|r\| 0.03 m, p95 0.13, 0 model-only cells, max 26.55 vs DSM 26.57. The tolerant IoU of 0.773 comes from trees (waiver is justified, see defect 8). |
| Massing | 4 | Matches the lidar and the photos: the bows, the stacks over both ends, the gap between C and A, the link, and the towers. The porch is a rectangular block, where the real one is a semicircular open portico (defect 1). The bows are 5-facet polygons, where the real ones are smooth curves. |
| A facades | 3 | Bay counts are right on the E front (3 + bow + 1 / porch / 1 + bow + 3), as are the attic storey, the belts and the four-column ends. But the signature entrance is wrong (defect 1), the windows are the wrong type and colour (defect 3), and the hoods / architrave surrounds do not appear on the real E front. |
| B / C facades | 3 | The street faces are right: on Fifth Ave, B is pale stone with a string course, small garden-level windows and wide multi-light windows. The courtyard faces of B and C are red brick with uniform white-framed windows, and the model has them as stone with the street-face module (defect 2). |
| Roofs | 4 | Hip, stacks, boxes, membranes and units are fitted to the lidar. The covering (tile or metal) is still unresolved. |
| Ground contact | 4 | No floating or buried openings in `audit.txt` or the renders. The porch climbs 4 risers (0.6 m), where the photo shows the portico door almost flush with the paved forecourt (part of defect 1). |
| Model quality | 4 | 26,984 tris, 7 materials (room for one more), SHADOW 492 / 3,000, COLLIDER 12,632 / 16,000, glass naming ok, 117 meshes closed. No `SIGN_` panel, although a real sign exists (defect 5). |

## Defects (priority order)

| # | Severity | What | Where | Fix |
|---|---|---|---|---|
| 1 | high | The Morewood entrance is an **open semicircular portico**: two free-standing Corinthian columns plus responds at the wall, a curved entablature, and a curved wrought-iron balcony rail on its roof. The door is arched with a fanlight and an ornate black iron grille. It opens onto the paved forecourt with about one low step. The model has an enclosed rectangular stone box with flat side walls, a side window on each, a flat door pair with a transom, a straight rail and 4 steps. | `M_PorchEast` and `F_A_PorchE/S/N_*` (G u 254.3–256.3, v 201.3–205.7; world ≈ 247.8, 212.7). Builder: `facades.py` `porch_walls` loop (~l. 388–420). | Replace the box with a half-round slab and entablature (radius ≈ 2.0 m about v 203.5 on the wall plane, z 14.55–15.15). Add two 0.45 m, 12-sided `MAT_Stone` columns on the arc at ±1.2 m, flat responds on the wall, and a curved `MAT_DarkBronze` rail on the slab. Cut an arched opening (1.8 m wide, springing ≈ 14.0, semicircular fanlight) in `F_A_E` with dark-iron door leaves. Drop the side walls, side windows and 3 of the 4 risers. Keep the massing top at 15.15 for the lidar, but make the portico space walkable: the slab should be the only collider above the columns. |
| 2 | high | The **courtyard faces of B and C are red brick**, with uniform single white-framed sash windows (about 1.0 m wide) in regular columns, over a grey stone / concrete garden-level base (Aug 2019 courtyard photo, both wings). The model makes every tower face `MAT_Stone` and uses the street-face module (alternating 1.80 / 0.55 m windows). The earlier defect 1 ("B / C are limestone") holds only for the street faces: Fifth Ave is confirmed as stone. | `F_B_S_*`, `F_C_N_*`, the courtyard-facing notch faces `F_B_NotchE/NotchS_*` and `F_C_NotchN_*`. Builder: `tower_face(..., finish(W, ztop, BRICK, ...))` with `BRICK = STONE` (`facades.py` l. 58, 619). | Add `MAT_Brick` (red-brown, the shared name; 8th material, so the pack is exactly at the 8-mesh limit) and give `tower_face` a `wall_mat` argument. Courtyard faces get brick above the garden-level string course and stone below it. Window module on those faces: single 1.0 m `t_window`s on an even pitch (≈ 2.5–2.7 m) with `MAT_WhiteSteel` frames, same sill / head. Street faces (`B_N`, `B_E`, `C_E`) stay stone. `C_S` (Morewood Pl) and the W ends (Devonshire) have no view: leave them stone and note it. |
| 3 | medium | A's windows are tall **multi-pane casements with a transom, in dark grey / bronze frames**, set in plain ashlar reveals with a sill. On the E front and the bows they have no cornice hoods and no architrave surrounds (Oct 2021 entrance photo, Aug 2019 Morewood photo). The model has white double-hung sashes (meeting rail + centre muntin), architraves on every window, and hoods on floors 1–2. This confirms the earlier defect 7, which was left open. | `a_window()` (`facades.py` l. 276–305) → the `*_detail` objects of `F_A_E_*`, `F_A_Bow*`, `F_A_S_*`, `F_A_N_*`, `F_A_W_*`. | Frames and bars in `MAT_DarkBronze`: a centre mullion, a transom bar at ~75 % of the height, and 2 horizontal glazing bars per leaf. Set `hood=False, surround=False` on A's E front and bows and keep the stone sill. The ends and the W side are not seen close up, so do the same for consistency. This also lowers the triangle count. |
| 4 | low | The floor-2 French door over the portico has a carved stone aedicule (scrolled pediment / cartouche over a moulded frame). The model has a plain hooded door. | `F_A_E` centre bay, floor 2 (`facades.py` l. 363–365). | Add a raised `MAT_Stone` frame plus a 0.3 m pediment block with a scroll profile over the door (a few boxes are enough). |
| 5 | low | **Sign missing**: a red CMU wayfinding panel reading "Mudge House" (with a small second line) on the E wall just N of the portico, about 1.2–1.8 m over grade. | E wall, G v ≈ 205.9–206.5, u = wall plane (world ≈ 248.0, 214.0). | `SIGN_1`: a box about 0.65 × 0.30 × 0.03 m, red, custom property `text = "Mudge House"`, as its own node. |
| 6 | low | The bows are smooth segmental curves in the photo. The model has 5 flat facets, which shows on the cornice and belt lines at the eye-level views (`indep/porch.png`, `indep/e_morewood.png`). | `M_BowSouth/North`, `M_BowSouthCornice/NorthCornice` and their skins | 9–12 facets on the arc. It costs only a few hundred tris. |
| 7 | low | These are not part of the hero, but the landscape spec should know about them. A raised stone terrace with a balustrade and steps runs along A's W side down to the lawn (Aug 2019). At the courtyard's W end there is an arcaded garden pavilion (3 round arches on columns, red-tile hip roof) behind the koi pond (Aug 2022). | Courtyard, x ≈ 190–228, y ≈ 192–226 | Landscape area spec, not the hero. |
| 8 | low (resolved) | NOTES §7.3, the "flat 13.0–13.8 surface W of B", is canopy, not a roof. In `renders/review/lidar_only.json`, 61 of the 71 lidar-only cells in G u 180–196, v 222–242 are multi-return. The 7 "solid" cells have 0.5–1.5 m return spread at 4–5.7 m over grade. | world x 182–188, y 227–239 | Nothing to model. Close the item. The IoU waiver reason stands. |
| 9 | low (integration) | The lane notes ask for all three ways in `hideProcedural`. **Do not add `way/27591703`.** `build_buildings.py` `merge_heroes` sets `hide: True` on every listed id, and that id is the hero's own key (the one carrying `model`), so the hero could be hidden. The current manifest (way/27591706 and way/27591702) is correct: A is replaced through `osm`. | `data/heroes/mudge_house.json` | Leave it as is. |

Not re-checked: B's and C's W ends and C's S face (no imagery reached them), A's roof covering, and the vestibule.

## Fixes after review (export pass, after the independent review)

Scripted and re-runnable: `src/massing.py` (portico slab, bow faceting) and `src/facades.py` (everything else); the
previous scripts and .blend were kept in the lane scratchpad only. Rebuild with
`blender -b blender/mudge_house.blend --python blender/reference/mudge_house/src/facades.py`. Renders after the fixes:
`renders/review/export/` (`portico_close` is a new close-up view in `multi.py`, plus `porch`, `e_morewood`, `court_n`,
`court_s`, `n_fifth`, `obl090`), all under `render-lock.mjs`.

- Defect 1 (high, portico): the enclosed porch box, its side walls, side windows and 4 risers are gone. `M_PorchEast`
  is now only the half-round entablature slab (radius 2.0 m about G v 203.5 on A's wall line, z 14.65–15.15, top kept at
  the lidar 15.15). Facade parts: a half-disc stone floor one 0.15 m step above the forecourt (grade 10.96, floor 11.11),
  two 12-sided stone columns (r 0.225 m) at ±1.2 m with bases, capitals and abaci, flat responds on the wall, a crown
  moulding round the slab and a curved `MAT_DarkBronze` rail on it (16 segments, 48 bars). The door in `F_A_E2` is
  arched: 1.70 m wide, springing 13.65, semicircular fanlight (apex 14.50, under the slab soffit), stone spandrels,
  soffit, archivolt and keystone, dark iron frame, kick panels, grille bars and radial fanlight bars over glass. The
  plinth is split round the door. Only the slab is solid above the columns, so the portico is walkable.
- Defect 2 (high, courtyard faces): new `MAT_BrickRed` (0.45, 0.20, 0.15), the shared red-brick name (Alumni Hall).
  `tower_face(..., court=True)` gives `B_S`, `C_N`, `B_NotchE`, `B_NotchS` and `C_NotchN` red brick above the string
  course and a stone garden level below it, with single 1.0 m `MAT_WhiteSteel` windows (with a meeting rail) on a 2.6 m
  pitch. `B_N`, `B_E`, `C_E` stay stone. `C_S` and the W ends stay stone too, because no imagery shows them.
  `MAT_BuffBrick` stays gone. That makes 8 visual materials and 8 packed meshes, exactly at the limit.
- Defect 3 (medium, A windows): `a_window` now makes dark-bronze casements with a centre mullion, a transom bar at 75 %
  of the height, 2 glazing bars per leaf, a stone sill, and no hood or architrave by default. This applies to every A
  window: the E front, bows, ends, W side, annex, link and vestibule. The N-end Juliet rails stay.
- Defect 4 (low, aedicule): the floor-2 French door gets a stone surround, consoles, a cornice, two scroll blocks and a
  cartouche.
- Defect 5 (low, sign): `SIGN_1` is a 0.65 × 0.30 × 0.03 m `MAT_SignRed` panel, `text = "Mudge House"`, `cm_collide = 0`,
  on the E wall at G v 205.65–206.25, 1.25–1.55 m over the forecourt. It is its own node, so it stays outside the
  8-mesh pack.
- Defect 6 (low, bows): the bay walls have 10 facets (was 5) and the bow cornices 16 (was 8). Each bay keeps three
  windows. Each window is split over a facet pair (1-2, 4-5, 7-8), and the facet joint forms its mullion.
- Defect 7 (landscape items): not part of the hero. The terrace on A's W side and the arcaded garden pavilion are noted
  in the manifest note for the landscape spec.
- Defect 8 (canopy W of B): closed. The IoU waiver reason now names it.
- Defect 9 (hideProcedural): kept as way/27591706 and way/27591702. `build_buildings.py` `merge_heroes` sets `hide`
  on every listed id, and A (`way/27591703`) is the manifest's own `osm`.

Numbers after the fixes:
- `hero.mjs verify --accept-iou …`: tolerant IoU 0.7733, roof median 0.03 m, p95 0.13 m, 0 model-only cells, max
  26.55 vs DSM 26.57. The gate passes with the waiver.
- `hero.mjs stats`: ok. 26,579 tris, SHADOW 640 / 3,000, COLLIDER 15,401 / 16,000 (the finer bows and the columns
  added about 2.8k), no collapse.
- `hero.mjs export` and `pack --glass-id`: `public/models/mudge_house.glb` is 718.2 kB, with 8 meshes / 8 primitives,
  26,569 tris and 850 punched glazing faces. `pack.json` is ok.
- Manifest: a `portico` viewpoint was added and the note updated.

Not done in this lane, because lanes may not commit or edit shared files: integration (`build_buildings.py`), the app
check, `tree_hero_clash.py --hero mudge_house --fix` with `build_landscape.py`, and the commit.
