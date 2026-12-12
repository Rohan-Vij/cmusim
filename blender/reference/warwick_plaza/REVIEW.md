# Warwick Plaza: independent fidelity review

2026-12-12. I did not build this model and I changed nothing in the .blend. Every probe ran in Blender `-b` without
saving. The renders and the Chrome session each held a `render-lock.mjs` slot (owner `warwick_plaza`).

Model: `WARWICK_PLAZA` in `blender/warwick_plaza.blend`. It has 22 mesh objects, 4,874 tris, 8 materials and `SIGN_1`.
The building is OSM way/166507535, 5048 Fifth Ave, a 1959 co-op apartment block. It is not CMU, so the manifest needs
`"cmu": false`.

Identity: confirmed. Google Maps puts "5048 Fifth Ave" (pin 40.44731, -79.93991) on this building, south of Fifth Ave
between 5030 and the 5100 Fifth Av Condo. The kinked Fifth Ave front, the rear wing with its two side steps, the
penthouse/overrun pair and the two white-outlined condenser groups all match the model plan.

Grids are as in NOTES: grid A is rotated −6.0° (W bar), grid B +17.3° (E bar). World coordinates are given as (x, y).

Evidence:
- `hero.mjs verify` and `hero.mjs stats`, re-run now (numbers below). verify ran without a waiver, so `hero/verify.json`
  is `ok: false` on the IoU gate. The export pass sets the waiver.
- `renders/review/probe.py` (read-only):
  - object inventory
  - builds `COLLIDER_WARWICK_PLAZA` in memory with `kit/proxies.py`
  - heightfield walks to the lobby door, the E door and the garage, and along the covered drive
  - horizontal collider rays and render-mesh first-hit rays into each door and into `SIGN_1`
  - a base-gap / glass-at-grade scan on every `M_Base` face
  - DEM transects
- `renders/review/multi.py`: headless WORKBENCH renders in `renders/review/`.
  - Overviews: `top`, `obl000…obl315`.
  - Eye level: `n_front`, `n_wbar`, `n_ebar`, `n_wcorner`, `lobby`, `canopy_drive`, `hood`, `e_door`, `e_end`,
    `garage`, `w_end`, `s_rear`, `sw_rear`.
  - Aerial: `roof`, `air_n`.
- Google imagery, viewed only (nothing saved or traced):
  - 2D satellite top-down.
  - 3D oblique looking S at the front (camera ≈ 40.44815, −79.93985).
  - 3D obliques from the E and the S: the E end and the whole rear are under tree canopy.
  - Street View, Sep 2026, Fifth Ave:
    - frontal on the kink at world ≈ (475, 289), heading 175
    - (465, 288) headings 195 and 200 at fov 35, on the W bar and lobby
    - (455, 288) heading 170 at fov 40, on the lobby door
    - (495, 291) heading 200, on the E bar, the drive-under and the E end
    - (510, 280) heading 230, on the E end
    - (445, 286) heading 150, on the W end

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.04 m, p95 0.19 m, bias −0.03 over 664 cells. 0 model-only cells. `model_max_z` 34.40 (the mast). The DSM max in the footprint, 44.88, is the hillside tree canopy over the wing. iou_lidar_tolerant 0.691 misses the gate only on the tree cells (street trees N, the hillside woods S/E/W), which NOTES and `src/iou_cells.py` explain. The worst cells, (476–485, 237–238) at 43.9–44.3, are tree crowns over the wing's S edge. |
| Massing | 5 | Matches the top-down: the bend at the kink, the wing's W step (wider at its S end) and E step, and the roof items. Those are the tall overrun with its mast to the S, the lower penthouse to the N, the condenser groups W and E inside white outlines, and the wing-roof unit row. The front slab is the right height in the S-looking 3D oblique. |
| N facade, floors 2–4 | 5 | Street View frontal: 4 stacks per bar, solid brick end bays, sea-green spandrels with three windows per stack, a thin white eave overhanging the brick, and stacked balconies at both ends. The model matches stack for stack (`n_front.png`). |
| Ground storey / canopy | 3 | The canopy span, the lower hood at the kink, the recessed walls, the doors beside each end bay, the cross-pattern header panels and the "WARWICK PLAZA" letters are all present and in the right places. But the lobby entrance is a 2.6 m full-height glass storefront where Street View shows a narrow dark doorway (defect 1). The brick walls also run solid to the soffit, where the real ones stop about 0.7 m below it, leaving a dark recessed band (defect 2). Defects 4–6 are smaller mismatches. |
| W and E ends | 4 | Three stacked balconies on each end (white slabs, dark green glass rails, sliding doors), the NE brick pier and the roll-up garage door on the EXIT drive all match Street View. Minus one: the balcony end returns are solid white panels, not glass (defect 7), and the garage door is dark charcoal, not light metal (defect 8). |
| Rear (S) and wing | 3 | Not visible in any imagery (trees), so the stacks are assumed, as NOTES says. That is acceptable. But the floor-2 windows on the wing's S face sit at or below the DEM (defect 3). |
| Roofs / rooftop | 4 | Coping, membrane, outlines, units, vents, mast and roof door are all present. The real condenser groups are 4–6 small units each, where the model has one block each (defect 11, cosmetic). |
| Ground contact | 4 | `probe.py`: 0 base gaps on every `M_Base` face at DEM + 0.05. Minus one: the floor-2 windows on the wing's S face are buried (defect 3), and both front door bottoms are 0.11–0.15 m below the DEM at the door plane (defect 10). |
| Entrances & street | 4 | All three entrances from NOTES (lobby, E side door, garage) are present, at grade and reachable. Lobby walks from v_A 322 → 312.6 (3 lanes): max rise 0.11 m, no lip. Collider rays stop at v_A 313.30 (the storefront frame plane), and the render ray hits `MAT_GlassDark` at (458.85, 266.80). E door: max rise 0.034, the collider stops at v_B 112.22 and the render ray hits glass at (488.79, 269.78). Garage: max rise 0.004, the collider stops at u_B 553.0 and the render ray hits the door at (497.28, 263.03). The covered drive walks end to end with rise ≤ 0.006. Minus one for the lobby door's form (defect 1). |
| Model quality | 5 | 4,874 / 60k tris. Shadow 334 / 3k. Collider 2,052 / 16k. 8 materials (the limit for 8 packed meshes), glass naming ok (`MAT_GlassDark`, `MAT_GlassRailTeal`, `MAT_SpandrelGlassSeaGreen`). Detail collections are `cm_collide = 0`. No coplanar faces found: sign, crosses, lip and coping are all offset or open-backed. |
| Signage | 4 | `SIGN_1` text `WARWICK PLAZA`, 10 tris. Its position (E end of the W bar wall, about 0.8 m under the soffit) matches Street View. Minus one: the real plaque has a second line, "5048" (defect 9). |

## Lidar (re-run now)

| Metric | Value | Target |
|---|---|---|
| iou_lidar_tolerant | 0.6912 | gate ≥ 0.95 ✘, target ≥ 0.97 ✘ (trees; waiver as in NOTES) |
| iou_lidar / iou_osm | 0.6201 / 0.9273 | |
| roof_residual_median_abs | 0.04 m | ≤ 0.15 ✔ |
| roof_residual_p95_abs | 0.19 m | ≤ 1.0 ✔ |
| roof_bias_median | −0.03 m | |
| cells_model_only_beyond_1m | 0 | 0 ✔ |
| cells_lidar_only_beyond_1m | 621 | street trees N, hillside woods S/E/W |
| model_max_z / DSM max | 34.40 / 44.88 | the DSM max is tree canopy |

`hero.mjs stats`: ok. 4,874 tris, 22 objects, 8 materials, shadow 334, collider 2,052, glass naming ok, signs ok.

Lidar check of the hood: points at z 18.86–18.93 lie only at u_A 440–444 and u_B 529–534, reaching v up to 319.1 (A)
and 118.1 (B). The main canopy returns at 19.52–19.58 run continuously from u_A 427 to u_B 547, 1.0–1.2 m beyond the
eave. The modelled extents are right for what the lidar can see.

## Prioritized defects

### HIGH

None. Massing, roof, the upper facades and all three entrances are right, and every approach is walkable.

### MEDIUM

**1. The lobby entrance is a narrow dark doorway, not a 2.6 m full-height glass storefront.**
- **Where:**
  - `src/facades.py`, "ground storey under the canopy": `sd0, sd1 = gw.L - 2.75, gw.L - 0.15`, the storefront frame
    box, the glass quad up to `CAN_TOP - CAN_T - 0.08` (19.20), two mullions and two pulls.
  - Door at grid A u 427.15–429.75, v 313.19 = world (458.8, 266.8). Render `lobby.png`.
- **Evidence:**
  - Street View (455, 288) heading 170 and (465, 288) heading 200, both at narrow fov.
  - Beside the W end bay there is one dark doorway about 1.0–1.2 m wide, with a ceiling light above it. It reaches
    from grade to the top of the brick screen wall (≈2.3 m), with the dark band of defect 2 above it.
  - To its E is the brick wall with the header cross.
  - No wide glass storefront is visible.
- **Fix:**
  - Set `sd0 = gw.L - 1.35` (keep `sd1 = gw.L - 0.15`). That gives a 1.2 m door against the end bay.
  - Glass (`MAT_GlassDark`) from `g_d` to `g_d + 2.30`.
  - One door leaf with a single pull, and no intermediate mullions.
  - Above the door the wall continues as in defect 2.
  - Keep the frame box in `N_Front` (collided), so the walk still stops at the door plane (v_A ≈ 313.30).
  - Shrink the landing to `sd0 - 0.2 … sd1 + 0.2`.

**2. The brick walls under the canopy stop about 0.7 m below the soffit. Above them is a dark recessed band. The model runs solid brick to the soffit.**
- **Where:**
  - `M_Base` front faces under the canopy: the W bar wall world (457.4, 266.8)–(467.8, 265.7), the E bar wall
    (480.3, 267.0)–(489.5, 269.9), and the drive-under faces between them.
  - Soffit at 19.28 (`CAN_TOP - CAN_T`).
  - Renders `hood.png`, `n_front.png`.
- **Evidence:**
  - Street View (495, 291) heading 200 and (465, 288) heading 200: on both bars the brick walls (with the cross
    patterns and the WARWICK PLAZA letters) are screen walls whose tops sit well below the canopy soffit.
  - Between the wall top and the soffit is a continuous dark band (lobby glazing or a shadowed recess), with soffit
    downlights in it.
- **Fix:**
  - In `facades.py`, add a `MAT_GlassDark` quad at w 0.02 on `gw` and `ge` (and on the two drive-under faces) from
    18.58 to 19.26 along the whole wall, except over the door.
  - Add a thin `MAT_TrimWhite` or `MAT_Concrete` coping box (w 0 … 0.12, z 18.52 … 18.58) on the wall top.
  - Leave `M_Base` alone (shadow source), so the collider is unchanged.
  - `SIGN_1` (18.12–18.46) and the crosses (≤ 18.45) stay below the band.

**3. Floor-2 windows on the wing's S face are at or below grade.**
- **Where:**
  - `S_Rear` / `S_RearDetail`. Edge `OFF[5]` runs world (465.7, 234.6)–(487.1, 236.5).
  - Window sill 20.05, spandrel bottom 19.58.
  - Render `s_rear.png`: the bottom window row meets the terrain toward the SE corner.
- **Evidence:**
  - DEM 1 m outside that face runs W → E: 19.95, 20.06, 20.20, 20.20, 20.18, 20.14, 20.20, 20.37, 20.51, 20.57, 20.71.
  - So the floor-2 sills are 0–0.66 m below grade along the whole face.
  - `probe.py` glass-at-grade finds 18 hits on this face (`S_Rear` spandrel glass at grade).
  - The wing's W (lower) and E faces have grade 19.2–19.7, just under the spandrel bottom. Those faces are fine.
- **Fix:**
  - In `stacks_even` / `stack`, sample `wall.gmin(s0, s1, w=1.0)` per stack.
  - Where it is above `WIN[0][0] - 0.30` (19.75), drop the floor-2 window and its sill/mullion/transom.
  - Start the spandrel at grade + 0.10 instead of `Z_UP0`.
  - Plain brick below is fine.
  - The rear is never seen in imagery, so stop there. Do not add a rear door unless evidence turns up.

### LOW

**4. The kink hood may be wider under the canopy than modelled.**
- **Where:** `M_CanopyHood`, u_A 440.0 → kink, kink → u_B 534.5, at world ≈ (470.2–477.4, 263.7–270.8).
- **Evidence:**
  - In Street View (475, 289) heading 175 and (495, 291) heading 200, the lowered soffit under the hood looks about
    10 m wide: roughly 6 m E and 4 m W of the kink.
  - The lidar sees its top (18.9) only within ±3 m of the kink. The parts under the main canopy can't be seen from
    the air.
- **Fix (optional):** extend only the hood's soffit (a 0.05 m `MAT_Concrete` plate at z 18.55, from the wall line to
  the canopy front edge, *not* beyond it) to u_A 438 and u_B 537. Keep the projecting nose as it is (lidar).

**5. The drive-under back wall: grey-green panels and a red column, not brick.**
- **Where:** `M_Base` faces at the deep recess, world (467.7, 264.4)–(474.2, 263.7)–(480.7, 265.7).
- **Evidence:** Street View (495, 291) heading 200. The back of the drive-under is a grey-green / teal panel wall,
  with a red-painted round column near the E bar side.
- **Fix:**
  - Put a `MAT_SpandrelGlassSeaGreen` panel quad at w 0.02 over the two deep-recess faces, from grade to 19.2.
  - No new material is allowed: 8 is the limit. The column can be left out, or made `MAT_Concrete` (≈0.3 m
    cylinder at world ≈ (476.8, 264.8)).

**6. Header-brick crosses: one larger pattern per bar, not two small ones.**
- **Where:** `header_cross(gw, fn, sd0 - 1.6, 17.9)`, `header_cross(gw, fn, sd0 - 3.3, 17.9)`,
  `header_cross(ge, fn, 3.2, 17.9)` and `header_cross(ge, fn, 5.0, 17.9)`.
- **Evidence:**
  - Street View shows one pattern per bar, about 3.5 m wide and 1.7 m tall.
  - It is a long dashed horizontal row near its top (≈18.3), with two long dashed vertical runs crossing it, plus a
    few loose headers lower left.
- **Fix:**
  - One call per bar, centred about 2.5 m E of the lobby door (W bar) and about 3 m W of the E door (E bar).
  - Horizontal run ±1.7 m at 18.2. Verticals at ±0.4 m from 17.0 to 18.4.
  - After defect 1 changes `sd0`, re-centre the W bar call.

**7. The balcony end returns are solid white panels, not glass.**
- **Where:** `end_balconies()`, the "side rails" loop. Each `rails.poly(..., RAIL, N=endwall.d)` sits at the N and S
  ends of each balcony (`W_EndRails`, `E_EndRails`).
- **Evidence:** Street View (445, 286) heading 150 (W end) and (510, 280) heading 230 (E end). The N return of each
  balcony reads as a solid white upstand about 1 m tall. The glass is only on the long outer face.
- **Fix:**
  - Replace each side poly with
    `endwall.box(rails, sx - 0.03, sx + 0.03, 0.0, w_edge - 0.02, f, f + 1.06, TRIM)`.
  - It can stay in RAIL_DETAIL (`cm_collide = 0`).

**8. The garage door is dark charcoal, not light metal.**
- **Where:** `E_End`, the door box `W_E.box(ee, gs0, gs1, 0.0, 0.10, g_g, g_g + 2.45, METAL, sides="F")`, and the
  slats in `E_EndRails`. World ≈ (497.3, 263.0). Render `garage.png`.
- **Evidence:** Street View (510, 280) heading 230 shows a dark grey roll-up door under the lowest balcony.
- **Fix:** use `MEMB` (`MAT_RoofMembraneDark`) for the door face and the slats. That keeps 8 materials.

**9. `SIGN_1` wording misses the house number.**
- **Where:** `SIGN_1`, world (464.6–467.3, 265.8–266.1), z 18.12–18.46.
- **Evidence:** Street View (495, 291) heading 200. The letters read "WARWICK PLAZA" with "5048" in smaller letters
  below.
- **Fix:**
  - Set `text` to `"WARWICK PLAZA\n^5048"` and raise the panel bottom to about 17.85 so both lines fit.
  - The letters are light metal, raised on brick. `data/signs.json` is shared, so the integrate step should add the
    style: light letters, `effect: "raised"`, no panel colour.

**10. Front door bottoms are 0.11–0.15 m below the DEM at the door plane.**
- **Where:**
  - Lobby: `g_d = gw.g(mid, 1.5)` = 15.35, but the DEM at the door plane (v_A 313.3) is 15.50.
  - E door: `g_e = ge.g(0.7, 1.5)`, but the DEM at v_B 112.2 is 15.46.
  - The concrete landings (top = sill + 0.02) are therefore under the terrain.
- **Fix:**
  - Sample the sill at w = 0.3 (just outside the door) and use `max()` over the door width.
  - Landing top = sill + 0.02.
  - The collider risers stay tiny (the walks show ≤ 0.11 m now).

**11. Condenser groups are single blocks. The real roofs carry 4–6 separate small units.**
- **Where:** `M_UnitW` (464.0–466.5, 255.6–262.0) and `M_UnitE2` (481.0–483.6, 258.3–262.4), plus their fan grilles
  in `Roof_Details`.
- **Fix (cosmetic, optional):**
  - Leave the massing blocks (lidar fit).
  - Add shallow dividing grooves, or two more fan-grille discs per block, in `Roof_Details`.
  - Do not split the massing.

**12. NOTES errata.**
- The dark ponding patch is on the **E** bar roof, at about world (492, 262), not the W bar. It is not modelled, so this
  is a documentation fix only.
- The "LOW CLEARANCE 9'3"" sign Street View shows W of the building is on the garage opening in the retaining wall at
  about (445–450, 262–268), which is landscape hand-off, not on the hood. The hood's own yellow sign is still not
  legible.
- After defect 1, update NOTES "Entrances" for the lobby door width.

**13. `hero/verify.json` is `ok: false`.** This is expected. The export pass must run verify / export / pack /
manifest with `--accept-iou` and the NOTES reason (621 lidar-only cells: Fifth Ave street trees and the hillside woods
over the wing and both ends).

## Notes for the export pass

- Fix 1–3 first. All three are local to `src/facades.py`, then re-run it after `massing.py`, as NOTES says. None of them
  changes `M_Upper` / `M_Eave`, so verify and the shadow proxy do not change.
- Materials are at the limit (8). Use only the existing ones: `MEMB` for the dark garage door,
  `MAT_SpandrelGlassSeaGreen` for the teal panels, `MAT_GlassDark` for the dark band.
- After the fixes, re-run `renders/review/probe.py`:
  - The lobby collider ray must still stop at v_A ≈ 313.3, and the render ray must hit `MAT_GlassDark` inside
    u_A 428.4–429.6.
  - The wing S face must report 0 glass-at-grade hits.
  - Re-render `lobby`, `hood`, `s_rear`, `garage` and `w_end` with `renders/review/multi.py`.
- Suggested manifest viewpoints (open sidewalk on Fifth Ave):
  - Frontal on the kink: world (475, 289), heading 175.
  - The lobby from the drive: world ≈ (459.7, 274.5), heading 186.
  - The E end and garage from the EXIT drive: world (510, 280), heading 230.
- Manifest: `"cmu": false`, name "Warwick Plaza". Sources: the apartments.com listing and the Estately / Weichert /
  BHHS listings (NOTES), and USGS 3DEP lidar. Leave the architect out (not found).

## Fixes after review (export pass, 2026-12-12)

All fixes are in `src/facades.py` (re-run after `massing.py`; it rebuilds every facade collection). `M_Upper`,
`M_Eave` and the roof items are unchanged, so the lidar fit and the shadow proxy are unchanged.

| # | defect | done |
|---|---|---|
| 1 | lobby storefront | Door is sd0 = gw.L-1.35 .. gw.L-0.15 (grid A u 427.15-428.35): one dark leaf 2.30 m tall, one pull, metal frame to sill+2.40 in `N_Front` (collides), 0.6 m landing. |
| 2 | screen walls | `MAT_GlassDark` band at w 0.02 from 18.58 to the soffit on the W and E lobby walls and the four drive-under faces, with a 0.06 m concrete coping (18.52-18.58). `M_Base` is unchanged. |
| 3 | wing floor-2 windows at grade | `stack()` samples the max DEM over the stack (w 0.3 / 0.5 / 1.0). It drops any window whose sill is less than 0.30 m above that and starts the spandrel at max(19.58, grade+0.35). 4 floor-2 windows were dropped, all on the wing's S face. The probe reports glass-at-grade 0 on that face. |
| 4 | hood soffit width | Concrete drop (18.55 to the soffit) under the main canopy from u_A 438 to 440 and u_B 534.5 to 537, behind the canopy front edge. The hood nose is unchanged. |
| 5 | drive-under back wall | `MAT_SpandrelGlassSeaGreen` panels with metal joints on the two back faces, over a concrete kerb (grade+0.35), and a 0.3 m concrete column at about (476.8, 264.8). |
| 6 | header crosses | One per bar: a dashed run of +/-1.7 m at 18.2 and verticals at +/-0.4 m from 17.0 to 18.4. On the W bar it sits between the letters and the door. |
| 7 | balcony end returns | Solid `MAT_TrimWhite` upstands, 0.06 m thick and 1.06 m tall. |
| 8 | garage door | Door face and slats are `MAT_RoofMembraneDark`. Still 8 materials. |
| 9 | sign | `SIGN_1` text is "WARWICK PLAZA\n^5048" and the panel runs 17.85-18.46. The `data/signs.json` style is left for integrate (shared file). |
| 10 | door sills | The lobby and E door sills are the max DEM across the door width, sampled 0.3 m out: lobby 15.49 (was 15.35), E 15.44 (was 15.36). Landing top is sill + 0.02. |
| 11 | condenser blocks | Not done (cosmetic). |
| 12 | NOTES errata | Fixed: ponding patch on the E bar, the LOW CLEARANCE sign is landscape, lobby door width. |
| 13 | IoU gate | verify, export, pack and manifest were run with `--accept-iou` (vegetation reason). |

Re-check (`renders/review/probe.py`, with the lobby lines moved to the new door centre u_A 427.75):
- Lobby walks max rise 0.13 m (0.08-0.13 across the door), not blocked. The collider ray stops at v_A 313.30 and the
  render ray hits `MAT_GlassDark` in `N_Front`.
- E door max rise 0.10 m, garage 0.004 m, covered drive 0.006 m.
- No base gaps. The only glass-at-grade hits are the two door leaves (correct).
- Renders: `renders/export/lobby.png`, `hood.png`, `s_rear.png`, `garage.png`, `w_end.png`, `n_wbar.png`.

`hero.mjs verify --accept-iou`: ok. roof median 0.04 m, p95 0.19 m, bias -0.03 m, iou_lidar_tolerant 0.6912 (waived:
621 lidar-only cells, all trees), model-only cells 0. `stats`: 4624 tris, 8 materials, shadow 334, collider 2082.
`pack --glass-id`: 141 kB, 8 meshes / 8 primitives, 4614 tris, ok.
