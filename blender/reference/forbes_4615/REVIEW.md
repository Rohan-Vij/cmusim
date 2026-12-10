# 4615 Forbes Avenue (`forbes_4615`, OSM way/44157444): independent fidelity review

Reviewer pass 3, 2026-12-09. I did not build this model and I changed nothing in it. The .blend was never saved: every
check ran from throwaway scripts in the session scratchpad (Blender `-b`, no `save_mainfile`, `os._exit`). The renders and
the Chrome session each held a `render-lock.mjs` slot (`forbes_4615`), released after each burst.
Model: `FORBES_4615` in `blender/forbes_4615.blend` (40 mesh objects, 6,880 tris, 9 materials), built by
`src/massing.py` + `src/facades.py`. CMU building (former GATF, map code FRB); OSM still names it CTTEC. The Chipotle
building (way/171843174) is not CMU and is not modelled. The manifest must not hide it, so don't pass it to `--hide`.

Evidence used:
- `hero.mjs verify` and `hero.mjs stats`, re-run by me. They match the facade pass's numbers.
- A world-space audit of all 40 objects: bounds in the building grid G, materials, `cm_collide`, `text`, zero-area
  faces (none), smooth faces (none), closure and signed volume (all 24 massing objects are closed with positive volume,
  so their normals face outward), and lowest vertices against the bilinear DEM.
- A coplanar scan: a face within 3 mm of another object's face that faces the same way.
- Lidar point grids (`src/_pts.npy`, 0.5 m and 1 m bins, max z) under and around the box: the front podium and stair
  (u -5..36, v -4.5..3), the east and west terraces, the rear face and towers, and the roof units. Roof-edge extents
  per 1 m strip.
- WORKBENCH renders in `renders/review/`, with the same shading as `render_view.py` and all from one Blender session:
  - `top` and 8 obliques (`obl_000`…`obl_315`; the heading is the camera's view direction);
  - eye-level `st_front`, `st_se` and `st_sw`, matched to the Street View positions below;
  - close-ups `cu_front_wells`, `cu_rear` and `cu_east_terrace`.
- Google imagery, viewed only and never saved:
  - Street View, Nov 2024: head-on from Forbes at the stair (4615 Forbes, heading 0); the SE corner from 4634 Forbes
    (heading 320); the SW corner from 4608 Forbes (heading 35).
  - The Google satellite top-down.
  - A Google 3D oblique from the north (heading 180, over Flossie Way).

## Scorecard (1–5)

| Area | Score | Justification |
|---|---|---|
| Scale & placement | 4 | Roof median 0.03 m, p95 0.28, bias −0.02. Model max 15.20 against DSM max 15.13. 0 model-only cells. The upper box follows the lidar roof (u −2.45..31.02, v −0.12..31.12), not the OSM ring (2.4 m east). The IoU gate is missed (`iou_lidar_tolerant` 0.8797), and the NOTES attribution holds: the tree row toward TCS Hall (DSM 7–9.7 m with ragged tops at u 33–36), the Chipotle / Pepper Space roofs across Zebina Way, and corner trees. One small misfit: the north face reads ~0.3 m further north than modelled (defect 5). |
| Massing | 3 | The cantilevered box, the corner and rear towers, the podium on a 3 m slope, the front tiers and the roof units are all right. Two street-level volumes are wrong. The two sidewalk-level recesses in the front podium are filled in (defect 1). The entry landing is modelled 0.6 m too high (defect 2). |
| Upper storey (egg-crate) | 4 | The tapered fins, flared heads and feet, toothed bands under a continuous coping, the 1.86 m module (17 bays on Forbes) and the solid rear end bays all match the head-on, SE and SW Street View. Missing: the blank precast end bays at the south ends of the E and W faces, visible at both front corners (defect 3). |
| Ground floor & entry | 3 | The 4 white columns (u 2.8 / 10.85 / 18.85 / 26.8) match the head-on view, and so do the bronze glass wall, the 4-door bank under `SIGN_1` and the east glass-then-brick wall. The SW view also confirms the west wall as brick with glass at the south end. Wrong: the door / landing level and the stair rise (defect 2). |
| Podium & terraces | 3 | The brick base walls, the stepped front tiers, the shrub planter, the low sidewalk wall with its pipe rail and the stair handrails all match. The terrace edges carry solid ~0.57 m parapets and planters (lidar line at 5.75), with white precast parapet blocks on the front-west and a capped parapet plus tube rail and white planter boxes on the east. The model has bare tube rails on an edge ~0.5 m too far east (defect 4). |
| Rear (Flossie Way) | 4 | The two towers, the solid end bays, the brick ground floor and the striped canopy east of the west tower all match the Google 3D view from the north. The canopy height is ambiguous in the lidar (defect 5), and the tower faces lack their horizontal bands (defect 7). |
| Roofs | 4 | Dark membrane, coping, the 9 measured units, the stack and the glazed hatch all match the top-down. RTU_E stops 1 m short of its south end, one small unit is missing, and the light curb outline is drawn as a closed rectangle where the satellite shows two open runs off the north parapet (defect 6). |
| Materials | 5 | 9 materials with shared names (`MAT_PrecastWhite`, `MAT_Glass`, `MAT_Brick`, `MAT_Concrete`, `MAT_DarkBronze`, `MAT_WhiteSteel`, `MAT_RoofMembrane`, `MAT_RooftopMetal`, `MAT_SignWhite`). Glass naming passes. Box-mapped UVs on every object. |
| Ground contact | 4 | All podium, tier, stair and tower bottoms are buried (1.87 / 3.28 / 4.66 against DEM 2.2–5.2). Columns, door frames and rail posts sit on their decks (F_Railings lowest at +0.06..0.15 m above DEM, which is a deck, not the ground). The rear service door sits at DEM. Ground contact itself is right; the deck heights that defects 1 and 2 change are wrong. |
| Model quality | 5 | 6,880 tris (≤ 60k). SHADOW 434 / 3,000, COLLIDER 4,896 / 16,000, `stats` ok. No zero-area or smooth faces, and all massing is closed with outward normals. The open meshes (F_Ground, F_Railings, F_Roof) are bottomless posts, columns and curbs standing on decks, which is fine. Same-facing coplanar overlaps occur only where the face is hidden or the material is the same: the soffit under each corner pier (0.6 × 0.6 m, PrecastWhite on PrecastWhite) and the 0.02 m tooth strips on the recessed bands. No visible z-fighting. |
| Signs | 4 | `SIGN_1` "4615 FORBES" is a 12-tri white panel over the doors, the right wording and place (head-on view). There is also a small dark plaque on a concrete pedestal at the top centre of the stair (defect 2 note). |

## Lidar metrics (re-run, no waiver)

`roof_residual_median_abs` 0.03, `roof_residual_p95_abs` 0.28, `roof_bias_median` −0.02, `iou_lidar_tolerant` 0.8797,
`iou_lidar` 0.7893, `iou_osm` 0.874, `cells_lidar_only_beyond_1m` 169, `cells_model_only_beyond_1m` 0,
`gate_missed` [iou], `targets_missed` [iou]. Worst cells (world x, y, model z, lidar z):
- (−194, −31) 12.47 / 13.61, (−194, −32) 12.47 / 13.53 and (−195..−197, −33..−34) 12.47 / 12.98–13.26: the gap between
  RTU_E and RTU_F, and RTU_E's missing south metre (defect 6).
- (−203, −37) and (−202, −37), 12.47 / 13.1: a small unit at u 9.0..10.0, v 8.5..9.5 (defect 6).
- (−204, −25) and (−205, −25), 13.75 / 13.27: the edge of RTU_H. Its interior reads 13.4–13.78, so this is a cell-edge
  effect and I accept it.

**The waiver is justified.** The lidar-only cells all lie outside the building: 136 east are the tree row (u 32.5..36.7,
DSM 5–9.7 with ragged tops; the SE Street View shows the trees by the TCS lawn), 35 west are the Chipotle roof (12.6–12.9)
and the low roofs in Zebina Way (6–8), and 7 north are corner trees. The waiver string in NOTES ("Lidar fit") can go into
the manifest as written. None of the fixes below changes the IoU materially. Defect 4 may take a few east cells off the
tree row's count.

## Prioritized defects

### HIGH

None.

### MEDIUM

**1. The two sidewalk-level recesses in the front podium are filled in.**
- **Where:**
  - west recess: u 3.5..7.0, v −1.6..2.6, world centre (−206.9, −45.2);
  - east recess: u 21.5..25.0, v −1.6..2.6, world centre (−188.9, −44.6).
  - They are modelled solid as `M_FrontTier_1` (top 4.40) and `M_Podium_W` (5.18), and as `M_FrontTier_2` and
    `M_Podium_E`.
- **Evidence:**
  - Lidar, 0.5 m bins: the west recess has **no returns at all** above ~4.3 (the class-1 floor is DEM + 1.5) from v −2.0
    to v 2.5. The same is true of the east recess. Right beside them, the terrace (5.15–5.3) and the parapets (5.6–5.8) are
    seen at u −3.5..3.5 and u 25.5..32 up to v 2.5. The flanking brick blocks (4.4–5.1) are seen at u 7..10 and
    u 18.5..21. A 5.18 deck at u 3.5..7 would show the same way.
  - Head-on Street View: west of the stair, between the high brick tier and the block beside the stair, you look down
    into a glazed lower storey under a white concrete parapet. East of the stair, between its brick block and the big
    shrub planter, there is a dark recessed doorway with brick side walls.
  - The podium is a full storey above the sidewalk (2.7 → 5.18), so these are entries into the lower floor.
- **Fix** (`massing.py` + `facades.py`):
  - Split `TIERS[0]` at 3.5 / 7.0 and `TIERS[1]` at 21.5 / 25.0, and cut `M_Podium_W` and `M_Podium_E` over the same u
    ranges from `PODIUM v0` back to v 2.6.
  - Put a floor at sidewalk grade (west DEM ~2.85, east ~2.45), with brick side walls up to the terrace.
  - Add a lower-storey `MAT_Glass` wall at v 2.6, from the floor to 5.0, with a door, and a white precast parapet
    (~0.3 × 0.6 m, top ~5.8) along the terrace edge over each recess.
  - Keep `F_SidewalkWall` in front of the west recess, as it is in the head-on view.
  - Re-run `src/lidar_only.py`; the IoU barely moves.

**2. The entry landing, doors and centre bay sit at 5.18, but the lidar puts them at ~4.55. The stair has 17 risers where it should have ~13.**
- **Where:**
  - `STAIR = (10.0, 18.5, −3.4, 1.8)`, `STAIR_N = 17` and `M_Podium_C` (top `GF_Z` 5.18) in `massing.py`;
  - the door bank `DOOR = (12.90, 16.50)` and the centre bay of the glass wall at `GF_Z` in `facades.py`.
  - World centre of the landing: (−196.2, −44.3).
- **Evidence:**
  - Lidar, 0.5 m bins: one **flat** surface at 4.45–4.65 covers u 12..20.5 from v −0.5 to v 2.0 (about 60 occupied
    bins, all within ±0.1). A flight of 0.15 / 0.31 steps would climb 1.2 m over those 2.5 m.
  - The brick blocks flanking the upper flight read the same 4.4–4.6 (u 7..10 and 18.5..21), and they look level with
    the top step in the head-on view.
  - The massing comment ("mid-flight returns 4.1–4.5 at v −0.4..0.3") read the front edge of this landing as the middle
    of the flight.
  - The terraces are 0.6 m higher on both sides (5.15–5.3, parapets 5.75). In the head-on view the white terrace
    parapets stand well above the top step.
- **Fix:**
  - Landing at 4.55. 13 risers of 0.150 from `SIDEWALK_Z` 2.60, with the treads kept at ~0.306, so the foot moves to
    v ≈ −2.2. Re-check the stair foot against the DEM, then extend the bottom flight so that the lower flight is wider
    than the upper one, as Street View shows.
  - Lower `M_Podium_C` (v 1.8..~6) to 4.55 over u ~10.85..18.85, between the two middle columns.
  - Drop the door bank, the 4 door leaves, the base rail and the glass of that bay to 4.55, and make the door head
    `Z_HEAD` 6.85. Keep `SIGN_1`'s height or lower it by 0.6 to keep it over the doors, whichever the head-on view
    supports.
  - Give the side bays a 0.6 m step or a brick curb up to the 5.18 terraces at u 10.85 and 18.85.
  - Optional: a small concrete pedestal (~0.6 × 0.4 × 1.0 m) at the top centre of the stair with a `SIGN_2` dark plaque,
    `text` `(building directory plaque)` (not legible).

**3. The E and W faces of the box are missing their blank precast end bays at the south (Forbes) corners.**
- **Where:**
  - `F_Upper_E` and `F_Upper_W`, which have fins and windows right up to the 0.9 m corner piers at SE (−181.1, −45.0)
    and SW (−214.6, −46.1).
  - `solid_end_bays(f)` in `facades.py` returns bays only for side "N".
- **Evidence:**
  - Street View from 4634 Forbes (SE, heading 320) and 4608 Forbes (SW, heading 35): the side face starts with one wide
    blank white panel, from the ledge band to the cornice, before the first fin. The front (S) face has windows right up
    to its corner.
  - Measured against the fin spacing next to it, the panel is about 3 modules (~5.5 m from the corner, ±1 module) on
    both sides. The rear end bays are solid in the same way.
- **Fix:**
  - In `solid_end_bays(f)`, add for side "E" the span s 0..~5.5, and for side "W" the span s (L − 5.5)..L. The face frame
    runs counter-clockwise, so the S end is at s 0 on E and at s L on W.
  - Skip the fins whose centre lies inside a solid span. Today only `tower_span` suppresses fins.
  - The infill box is already written (`PRECAST`, from `LEDGE_TOP` to `CORNICE_BOT`). Keep the teeth in the bands over
    it, as on the N face.
  - Check the N ends of E and W on a view from the TCS Hall lawn (E) before mirroring them there.

### LOW

**4. The terrace edges are solid parapets / planters; the model has bare tube rails, and the east edge is ~0.5 m too far out.**
- **Where:**
  - `F_Railings` (`tube_rail` on `E_RAIL` u 32.35, `W_RAIL` u −3.35 and `F_RAIL` v −0.04);
  - `PODIUM` u1 = 32.50.
  - World: the east edge runs (−181.1, −44.0)…(−182.1, −14.3), and the west edge is around (−215.7, −36.0).
- **Evidence:**
  - Lidar: a continuous line at 5.69–5.83 at u 31.0..32.0 for every bin from v 0 to v 31. It sits 0.57 m above the
    5.2 deck seen at u 30..31, and the returns fall off past u 32.
  - The same 5.6–5.8 line runs at u −4.0..−2.5 (v 0..19) and at v −1..0 (u −3.5..3.5). No bin reaches the 6.23 top of
    a 1.05 m rail.
  - Street View: the front-west terrace edge is a row of white precast parapet blocks. On the east, the brick podium wall
    has a light concrete cap, and the white tube railing and white planter boxes stand on it.
- **Fix:**
  - Set `PODIUM` u1 to ~32.0.
  - Add a capped parapet / planter: `MAT_Brick` with a `MAT_Concrete` cap, 0.5–0.6 m wide, top 5.75. Put it on the east
    edge (u 31.4..32.0) and on the front east of the stair to u 32.
  - On the front-west and the west edge, use white precast parapet blocks (`MAT_PrecastWhite`, ~0.35 m thick, top 5.75).
  - Keep the white tube rail only on the east parapet (on top of it), and add 3–4 white planter boxes at the SE corner.

**5. North face and rear canopy.**
- **Where:** `BOX` v1 31.12 (world N face (−198.2, −14.3)), and the canopy box u 4.10..7.40, z 6.88–7.02, out to
  v 33.32 (`facades.py`, rear).
- **Evidence:**
  - Roof returns (12.2–12.8) reach v 31.4–31.66 at u 8..29. The rear ledge-band returns (8.8–9.0) reach v 31.3–31.6.
    The S edge overshoots its face by only ~0.1–0.2, so the N face is probably at v ≈ 31.3–31.4.
  - East of tower N1 (u 4.0..7.8), the lidar shows a second surface at **8.8–8.97** reaching v 32.3–32.8, as well as
    the scattered 6.4–7.4 returns.
- **Fix:**
  - Optional: move `BOX` v1 to 31.30 and re-verify.
  - Check the canopy on the Google 3D rear view. If the striped canopy is the 8.9 surface, raise it to ~8.85–8.97 and
    shorten it to v ~32.8. Otherwise add a second flat hood at 8.9 over u 4.0..7.8.

**6. Roof details.**
- **Where:**
  - `M_RTU_E` (v 12.5..15.5): the lidar reads 13.2 at u 15.5..18.5 from v 11.0, at world (−195.5, −33.8).
  - A small unit at u 9.0..10.0, v 8.5..9.5, top ~13.75, at world (−202.9, −36.6).
  - Ducts at 13.07–13.3 between RTU_E and RTU_F (u 18.5..19.0, v 13..15).
  - The roof curb in `F_Roof`.
- **Evidence:**
  - Lidar grid above 12.7, which covers the worst cells above.
  - Satellite top-down: the light curb is **not** a closed rectangle. It is one run from the north parapet at u ~3.1
    down to v ~20.2 and then east to the units, and another from the north parapet at u ~23.4 down to v ~27.7 and then
    east to the east parapet.
- **Fix:**
  - Set RTU_E v0 to 11.0 and add `M_RTU_I` (9.0, 10.0, 8.5, 9.5, 13.75) plus a 0.5 m duct box between E and F at 13.25.
  - Redraw the curb as those two open runs and drop its north side at v 29.9.

**7. The rear towers are plain blocks.**
- **Where:** `M_Tower_N1` / `M_Tower_N2` north faces (v 32.55), N1 at world (−211.0, −13.3).
- **Evidence:** Lidar returns at 6.67–7.07 and 10.5–10.95 along the N1 face (u 0.6..3.5, v 32.3–32.5), meaning ledges or
  sills at two levels. The Google 3D view from the north shows dark horizontal bands across both towers.
- **Fix:** On each tower face, add two recessed dark bands (`MAT_DarkBronze` louvres, ~0.8 m tall) with precast sills at
  6.9 and 10.8.

## Notes for the export pass

- The budget has plenty of room (6,880 / 60,000 tris), so defects 1–4 can be done in full.
- After defects 1 and 2, re-run `hero.mjs verify` and `src/lidar_only.py`. The model-only count must stay 0, and the
  recesses only remove sub-threshold geometry. Export with the NOTES waiver.
- The comment in `src/prof.py` says "+v = north, toward Forbes Ave". Forbes is to the south; fix the comment.
- Manifest: hide only the building's own way. The Chipotle way/171843174 stays procedural, ~2.8 m west of the nearest
  model geometry (the podium at u −3.5).

## Fixes after review (export pass, 2026-12-09)

All changes are scripted in `src/massing.py` and `src/facades.py` (re-run `facades.py`, which re-execs `massing.py`,
box-maps UVs at 1 unit = 1 m, verifies and saves). Pre-fix copies: `src/massing_preexport.py.bak`,
`src/facades_preexport.py.bak`. Check renders: `renders/export/` (front, se, sw, rear, top).

1. **Recesses (MEDIUM 1), fixed.** The front is now split by the lidar (0.5 m bins of returns below 8 m): west terrace
   u -3.5..3.5 at 5.18 out to v -1.6 (`M_Podium_W_Front`), west recess u 3.5..7.0 and east recess u 21.5..25.0 as sunken
   courts at the front-edge DEM (2.69 / 2.25, `M_Recess_W` / `_E`) from v -1.6 to 2.6, brick-sided by the neighbouring
   blocks. Each has a lower-storey glass wall with bronze mullions and a door against the podium at v 2.6, under a white
   precast parapet (4.85-5.80). Tube-rail guards on the recess sides. `F_SidewalkWall` kept in front of the west recess.
2. **Landing (MEDIUM 2), fixed.** Landing at 4.55 (`M_Landing`) over u 8.58..20.83 (the lidar's flat 4.45-4.65 surface
   runs u 8.5..20.5, wider than the reviewer's 10.85..18.85; the edges are the glass wall's mullions 7 and 16). Stair: 13
   risers of 0.150 and treads of 0.306 from 2.60 at v -3.4 to the landing edge at v 0.27. The entry glass bay, the two
   middle columns and the door bank drop to 4.55 (`M_GroundFloor_Lobby` fills the bay); doors 2.30 m high with a door
   head at 6.85 and glass transom up to the unchanged 7.45 line, so SIGN_1 keeps its place. The 0.6 m step up to the
   5.18 terraces is at u 8.58 / 20.83 (cheek terraces `M_Podium_W_Cheek` / `_E_Cheek`). Stair handrails end at
   landing + 0.9. No SIGN_2 pedestal (optional; not seen in the lidar).
3. **Solid end bays (MEDIUM 3), fixed.** `solid_end_bays` returns 3 modules (s 0.9..6.45) at the S end of E and of W
   (s L-6.45..L-0.9). The fins inside are dropped, the teeth kept over the infill, windows skipped. The N ends of E and W
   were not checked against imagery and stay glazed. 52 fins, 114 teeth, 54 windows.
4. **Parapets (LOW 4), fixed.** `PODIUM` u1 32.00. Brick parapet with a concrete cap (top 5.75, 0.55 wide) on the east
   edge (u 31.45..32.00, full length) and the front-east edge (v -0.12..0.43, u 25.0..31.45) plus the east recess's east
   side; the white tube rail on top of the east parapet only (0.45 m); 4 white planter boxes at the SE corner. White
   precast parapet blocks (0.36 thick, top 5.75, 2.4 m joints) on the front-west (v -1.6..-1.24) and the west edge to
   v 19; tube rail on the west edge v 19..25.
5. **North face / canopy (LOW 5), fixed.** `BOX` v1 31.12 -> 31.30 (podium, ground floor and N fins follow). Added a flat
   precast hood at 8.80-8.95 over u 4.0..7.8 out to v 32.8 off the ledge band; the striped canopy at 6.88-7.02 kept
   (both surfaces are in the lidar).
6. **Roof (LOW 6), fixed.** RTU_E v0 11.0; `M_RTU_I` (9.0, 10.0, 8.5, 9.5, 13.75); `M_RTU_Duct` (18.5, 19.0, 13, 15,
   13.25). The curb is two open runs off the north parapet (u 3.1 down to v 20.2 then east to RTU_H; u 23.4 down to
   v 27.7 then east to the parapet).
7. **Tower bands (LOW 7), fixed.** Each tower's north face carries two dark bronze louvre bands (0.8 m, 7 blades) over
   precast sills at 6.75-6.90 and 10.65-10.80.
8. `src/prof.py` comment: +v is north, away from Forbes Ave.

**Re-verify** (`hero.mjs verify --accept-iou` with the NOTES waiver): roof median 0.03, p95 0.26 (was 0.28), bias -0.02,
`iou_lidar_tolerant` 0.8767 (was 0.8797: the east edge moved in 0.5 m and its tube rail no longer reaches into the tree
row), lidar-only 173, model-only 0, gate ok with waiver. **Stats:** 7,576 tris, 9 materials, glass naming ok, SHADOW 548 /
3,000, COLLIDER 5,202 / 16,000 (not collapsed). **Pack** (`--glass-id`): `public/models/forbes_4615.glb` 253.4 kB,
8 meshes / 8 primitives, 7,564 tris, 8 materials + SIGN_1 ("4615 FORBES"), `ok: true`. Manifest hides nothing else:
the Chipotle way/171843174 stays procedural.
