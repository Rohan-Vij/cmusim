# Bellefield Towers (`bellefield_towers`, OSM way/104205387): independent fidelity review

Reviewer pass 3, 2026-12-11. I did not build this model and changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). Webster Hall's
.blend and glb were only read, for the shared alley. Every render batch and the Chrome session held a `render-lock.mjs`
slot (`bellefield_towers`), released after each one.
Model: `BELLEFIELD_TOWERS` in `blender/bellefield_towers.blend` (33 mesh objects, 11,376 tris, 8 materials), built by
`src/massing.py` + `src/facades.py`. Not CMU (`cmu:false`).

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me. The numbers match NOTES exactly.
- An audit of all 33 objects: world bounds, materials, `cm_collide`, `text`, zero-area faces (none), smooth faces (none),
  massing closure (all 14 `M_*` closed, positive volume).
- A coplanar scan across all objects (face centre within 3 mm of another face, |n·n′| > 0.999).
- Loose-part feet against the bilinear DEM, the DSM over the core roof and the north-wing / garage gap, and plan overlaps
  against Webster Hall's massing (`M_WestAnnex`, `M_WestPassage`) and the procedural neighbours in `ref.json`.
- WORKBENCH renders in `renders/review/`, with `public/models/webster_hall.glb` imported for context:
  - `top` and 8 obliques (`obl_000`…`obl_315`; the number is the camera's view heading);
  - 8 eye-level views: `st_w`, `st_sw`, `st_fifth`, `st_ent5`, `st_lobby`, `st_garage`, `st_nw`, `st_alley`;
  - one aerial, `air_se`;
  - backface-culled checks `bf_sw`, `bf_ne` and `bf_curve_low` (no holes, so no flipped skins).
- Street View, viewed only and never saved:
  - Fifth Ave across from 4401 (pano `31H568cjlQKls4xLpEC9Tw`, heading 10);
  - the SW corner and bell tower (Nov 2024, `bzzuajGfai6RSms8Weqmkw`, headings 30 and 20 pitched up);
  - N Bellefield Ave (Nov 2024, `VZWhgMY2nfPkEAVdOQpJJg`, heading 90).

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof median 0.03 m, p95 0.19, bias 0.00, 0 model-only cells, model max 50.28 against DSM 50.5, `iou_osm` 0.95. The IoU gate fails (`iou_lidar_tolerant` 0.7776), but the lidar-only sample cells check out: the garage deck at y 270–276, Webster and the alley at x −516..−513, street trees on Fifth (DSM 19–24 at (−519..−522, 202–204)) and the NW trees. The NOTES waiver is justified as written. |
| Massing | 4 | The slab with the R 14.75 curve, the brick core with its rounded SW corner, the overrun, the deck, the north wing, the low E strips and the SE vestibule all match the obliques and lidar. The 1 m gap between the north wing (v 428.55) and the garage (v 429.55) is real: the DSM reads ground (11.6–12.4) at v 428.5–429.0. The core's east projection is assumed full height and runs 0.3 m into Webster's `M_WestPassage` (defect 4). |
| N Bellefield Ave (W) | 4 | Street View confirms the 2-storey parking podium: cream tile, a mauve-rose base and stripes, the terrace with short round columns and railing, and the 3rd floor set back. It also confirms the tall round columns in front of the recessed lobby and the sign band at the lobby. The garage openings are simplified (defect 6). |
| SW curve & ribbons | 5 | 5 slab ribbons over the recessed 3rd floor, wrapping the curve without a break, as in the Nov 2024 corner pano. There are tall columns at the curve, a rose stripe, and a blue-tinted ribbon over cream spandrels. The 8-storey count holds. |
| Fifth Ave face & 4401 entrance | 3 | The 10.4 m straight face, its pier-framed light group, the 2-storey storefront on a maroon plinth, the brick core with the glass-block stack and the medallion all read right. But Fifth Ave now shows **two** 4401 entrances side by side (this one plus Webster's annex door, defect 1), and the tan pier block east of the steps is missing (defect 2). |
| N / E faces | 4 | Punched windows with cream surrounds, 6 per floor on the N face. The E face is hidden from every public street, so it was not verified. |
| Roofs | 4 | The parapet, metal coping, core and overrun copings and deck are right. The core roof sits slightly low against its DSM (defect 8). |
| Entrances & street | 3 | The main lobby doors (−544.3, 226.2) are flush with the arcade (sill 10.90, grade 10.83–10.93). The Fifth stair has 7 risers of 0.154 m (≤ 0.35), rails are `cm_collide = 0` and the cheek walls flank the flight without blocking it. The garage porch door is at grade. The score is lowered for the duplicated Fifth Ave entrance (defect 1). |
| Ground contact | 5 | Every column foot and skin reaches the DEM. The only raised bottoms are the intended sills: the lobby glass on the curve at 10.90 over a rose plinth (0.56–0.79 m above the sloping sidewalk), the Fifth storefront at 10.90 over its 1.2 m plinth, and the 4401 doors at 10.90 over the landing. |
| Model quality | 5 | 11,376 tris (≤ 60k), 8 materials, SHADOW 518 / 3000, COLLIDER 6,474 / 16,000, glass naming ok. There are no zero-area faces, no smooth faces and no holes with backface culling. The only same-facing coplanar overlap that can show is 2.5 m² under the garage porch (defect 5). |
| Signs | 4 | `SIGN_1` "Bellefield Towers / ^100 North Bellefield Ave" matches the lobby band in Street View. `SIGN_2` is a note, but the header is partly legible (defect 7). |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.03, `roof_residual_p95_abs` 0.19, `roof_bias_median` 0.00, `iou_lidar_tolerant` 0.7776,
`iou_lidar` 0.7084, `iou_osm` 0.9497, `cells_lidar_only_beyond_1m` 511, `cells_model_only_beyond_1m` 0,
`gate_missed` [iou], `targets_missed` [iou]. All 15 worst cells are on the core roof (model 45.58 against 46.0–46.5).

Over the core roof, excluding the overrun, the DSM gives p10 45.56, p50 45.66, p75 45.95 and p90 46.23 (239 cells). The
level is right and the upper tail is rooftop equipment (defect 8).

**The waiver is justified.** Use the `--accept-iou` text from NOTES (pass 1 "Lidar check") unchanged.

## Open question: the bell tower

The Bellefield Presbyterian Church bell tower (OSM `way/104206036`) is **2.0 m** from the nearest hero footprint at its
closest point. It neither lies in nor touches this outline, so it is correctly left out of this model and must **not**
be passed to `--hide`.

As things stand, the sim draws it as a procedural flat beige box: 33.56 m tall, top 43.38, against real pinnacles at about
43.7 and a lidar maximum of 46.15. That box stands 2 m in front of the hero's showpiece corner. The tower is the landmark
of the Fifth / Bellefield corner (Osterling 1889, Gothic sandstone: an open belfry with paired lancets, corner turrets and
pinnacles, and a pointed-arch portal with a red door). It deserves its own hero, e.g. `bellefield_church_tower`
(`cmu:false`, OSM `way/104206036`). This is for the orchestrator, not the export lane.

## Prioritized defects

### HIGH

**1. Fifth Ave now shows two "4401 Fifth Ave" entrances side by side.**
- **Where:**
  - This hero: `S_FifthEntrance` on `M_LowSE_S`. The doors are centred at (−516.2, 210.7) with sill 10.90, on 7 risers
    from the 9.82 sidewalk.
  - Webster Hall's committed `webster_hall.glb`: `F_WestAnnex_S2` / `F_WestAnnex_S2_d` with a glazed pair and 3 steps.
    Their centre is about (−511.9, 212.2), sill about DEM + 0.54, 4.3 m east of this hero's door.
  - See `renders/review/st_ent5.png`, `st_alley.png` and `obl_000.png`.
- **Evidence:**
  - Street View from across Fifth Ave (heading 10) shows one brick vestibule with one glazed double door up one step
    flight, next to the Bellefield face. East of it there is only a lower tan block or pier, then Webster's base.
  - The lidar agrees with this hero. The 15.4 m vestibule roof edge runs to y ≈ 210.5 over (−516, 210). The DSM is ground
    (9.75–9.85) at x −514..−512, y 207–213, which is the open alley mouth where Webster's annex door now stands.
- **Fix:**
  - Keep this hero's entrance as it is.
  - The integrator (this lane may not edit Webster files) should re-run Webster's `facades.py` with the `annex` S-face door
    and steps removed (`kind == "annex"`, `W.side == "S"` branch). Then re-export and re-pack `webster_hall`.
  - Ideally also pull `M_WestAnnex`'s south face back to the lidar edge (y ≈ 214 at x −513), or replace it with the tan pier
    of defect 2.
  - Until then, note the conflict in this manifest's `modelNote`.

### MEDIUM

**2. The tan pier block in front of the vestibule, east of the steps, is missing.**
- **Where:** about world x −515.0..−514.0, y 206.2..210.3 (u ≈ −419.5..−418.8, just west of Webster's `PASS_W`), between
  `S_FifthEntrance`'s east rose cheek wall and the alley mouth.
- **Evidence:**
  - DSM 13.0–13.8 at (−515..−514, 206–210), against 9.8 sidewalk and 15.4 vestibule roof. These are some of the "3–7 m plaza
    returns" in NOTES.
  - In Street View (heading 10) a beige / tan block about one storey high stands forward of the brick vestibule, right of
    the doors. It is also the "lower tan block with a dark tiled pier" in the Webster review.
- **Fix:**
  - Add a solid block in `S_FifthEntrance`: `MAT_PrecastTan` with a `MAT_TileRose` base course, about 1.0 m wide (u) ×
    4.0 m deep (v), from DEM − 0.3 to 13.6, its south face on the sidewalk line (y ≈ 206.3).
  - Keep the east cheek wall of the stair inside it.
  - It must stop at u −418.75 so it does not overlap Webster's annex.

### LOW

**3. Bell tower: open question, not a model defect.** See "Open question: the bell tower" above. No change to this model.

**4. `M_Core` (and `M_LowEast_S` / `_N`) run into Webster's `M_WestPassage`.**
- **Where:** a 0.3 m strip, u −418.75..−418.45 over the core's full length v 378.75..405.65. The overlap is 8.5 m² in plan
  for the core, plus 1.5 / 1.8 m² for the low E blocks, from ground to 12.75.
- **Effect:** the faces are not coplanar, so there is no z-fighting. The interpenetration is hidden inside the passage, and
  the colliders simply overlap.
- **Fix:** optional. Trim the core below 12.75 to u −418.75, or leave it: the lidar core-roof returns do reach u −418.5.

**5. The garage porch soffit z-fights.**
- **Where:** `W_Podium` and `M_BodyBaseHi` both have downward faces at z 13.70, covering about 2.5 m² around
  (−552.2, 241.7).
- **Fix:** drop the `W_Podium` soffit face where `M_BodyBaseHi` already closes it, or lower that face by 5 mm.

**6. The garage openings are simplified.**
- **Where:** `M_BodyBaseLo` bay (v 405.6–414.6) and the `W_Podium` porch, at (−553, 245).
- **Evidence:** in Street View (heading 90), from north to south: a narrow opening (bins), a round column, the wide gated
  vehicle opening under the "CLEARANCE" header, a column, a glass-block wall, a column.
- **Model:** one wide dark bay, then the porch with a steel door and a glass-block panel.
- **Fix:** optional. Split the bay with one round column (D ≈ 0.8) at about v 412.5, giving a narrow north opening plus the
  main opening.

**7. `SIGN_2` (garage header) is partly legible.**
- **Evidence:** Street View reads "CLEARANCE 6'…", but the rest is not legible.
- **Fix:** keep it as a note, e.g. `(garage clearance header: "CLEARANCE 6'…", height figure not legible)`. Never draw a
  guessed figure.

**8. The core roof is about 0.1 m low and has no equipment.**
- **Where:** `M_Core` top 45.58, against a DSM median of 45.66 and p90 of 46.23. All 15 worst verify cells are here.
- **Fix:** optional, since it is within target. Raise it to 45.65, or add 2–3 low units (0.5–0.7 m) where the DSM is above
  46.0: about (−526, 232), (−530, 245) and (−535, 242). Re-run verify and watch p95.

**9. Tiny same-facing overlaps (nit).**
- `W_LobbyMullions` and `W_TerraceMullions` share a mullion at (−546.89, 233.69, 19.4) (0.29 m²).
- `E_Core` and `M_LowSE_N` share 0.37 m² at (−520.55, 222.82, 18.25).
- **Fix:** delete one of each pair.

## Not defects (checked)

- The "three OSM parts" are the `#auto0..2` lidar-step parts of `way/104205387` itself, so hiding the way hides all three.
  No extra `--hide` is needed.
- `MAT_BrickRed` is identical to Webster's (0.45, 0.20, 0.15). `MAT_RoofMembraneDark` colours differ between heroes, but
  per-hero roof tones are normal.
- The NW canopy (about (−561, 256)) belongs to the garage and is correctly left out.

## Fixes after review (export pass)

Scripts: `src/massing.py` then `src/facades.py` (both re-runnable; pre-fix copies in `src/*_preexport.py.bak`). Box UVs
(1 m) are re-applied to every mesh by both scripts. Check renders: `renders/export/` (ent5, ent5_side, garage, core_roof, alley).

| # | Defect | Outcome |
|---|---|---|
| 1 (high) | Two "4401 Fifth Ave" entrances | **Not fixable in this lane.** This hero's entrance is kept unchanged (Street View and lidar agree with it). The conflict is written into the manifest `note`: at integrate, remove the door and steps of webster_hall's annex S face (`F_WestAnnex_S2`, `F_WestAnnex_S2_d`), ideally pull `M_WestAnnex`'s south face back to y ~214 at x -513, then re-export and re-pack webster_hall. |
| 2 (medium) | Missing tan pier east of the 4401 steps | **Fixed.** `S_FifthEntrance` gets a solid `MAT_PrecastTan` pier with a `MAT_TileRose` base course and a cap: u -419.45..-418.75 (0.7 m, stops at Webster's PASS_W), from the vestibule face (v 365.6) 5.1 m out to the DSM front edge (v 360.5, y ~206.2), ground-0.3 to 13.60 (+0.12 cap). DSM 13.0-13.8 along that strip. The flight is narrowed to u -423.15..-419.45 (3.7 m) so the pier takes the old east cheek wall; doors and the three handrails are unchanged in position. |
| 3 (low) | Bell tower | No change. Not in `hideProcedural`; noted in the manifest as an open question (own hero, e.g. `bellefield_church_tower`, way/104206036, cmu:false). |
| 4 (low) | Core runs 0.3 m into Webster's `M_WestPassage` | **Fixed.** New `M_CoreBase` (ground..12.75) stops at u -418.75; `M_Core` (12.75..top) keeps u -418.45 above the passage roof. `M_LowEast_S` / `_N` now stop at u -418.75. |
| 5 (low) | Garage porch soffit z-fight at 13.70 | **Fixed.** The clearance header beam now hangs 0.15 m below the soffit (13.55..14.30), so no face is coplanar with `M_BodyBaseHi`'s underside. |
| 6 (low) | Garage openings simplified | **Fixed.** Porch columns moved to v 412.6 / 405.2 / 399.6: a narrow north opening (bins), column, the 7.4 m vehicle opening, column, glass-block panel + steel door, column. |
| 7 (low) | `SIGN_2` partly legible | **Fixed.** Text is now the note `(garage clearance header: "CLEARANCE 6'...", height figure not legible)`. |
| 8 (low) | Core roof 0.1 m low, no equipment | **Fixed.** Core roof raised to 45.65 (DSM median 45.66); core and overrun copings up to +0.45 (rim returns 46.0-46.2); four small units (1.2-1.4 m square, tops 46.40-46.55) at the isolated DSM high spots (-526, 232), (-530.3, 245.6), (-530.6, 242), (-535, 242). |
| 9 (nit) | Duplicate coplanar faces | **Fixed.** The terrace mullion row drops its last mullion (the lobby wall's mullion at POD_S stays). The lowest glass-block panel on the core starts 5 cm above the `M_LowSE_N` roof (18.25) and has no sill there. |

### Verify and budgets after the fixes

`hero.mjs verify --accept-iou "<waiver from NOTES>"`: `roof_residual_median_abs` 0.03, `roof_residual_p95_abs` **0.14** (was 0.19),
`iou_lidar_tolerant` 0.7798 (was 0.7776; gate waived, same reason as NOTES), `iou_lidar` 0.708, `iou_osm` 0.9526,
`cells_model_only_beyond_1m` 0, `model_max_z` 50.48 (DSM 50.5). Worst cell now 0.68 m (core roof, -524/235).

`hero.mjs stats`: 11,438 tris, 8 materials, glass naming ok, signs ok, `SHADOW_BELLEFIELD_TOWERS` 543, `COLLIDER_BELLEFIELD_TOWERS`
6,529 (no collapse). Pack (`--glass-id`): `public/models/bellefield_towers.glb` 344.5 kB, 8 meshes / 8 primitives, 11,414 tris,
`pack.json` ok. Manifest `data/heroes/bellefield_towers.json`: `cmu: false`, `hideProcedural: []`, floorHeight 3.85, three viewpoints.
