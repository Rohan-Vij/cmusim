# 4612 Henry St. (`henry_4612`, OSM way/173059417): massing notes for the facade pass

CMU-owned (map code UT). The CMU listing calls it retail with apartments over. On the street it reads as a
**two-storey wood-frame house**: slate blue-grey clapboard, cream trim, side-gabled roof with dark asphalt shingles,
and a lower two-storey rear wing. It stands on the S side of Henry St, second lot E of S Craig St. The corner building
way/173057992 is ~4 m W across a side yard. Zebina Way (an alley along the INI parking lot) runs past the E gable.
The footprint is ~131 m² and the ridge is ~10.2 m above grade.

Script: `src/massing.py` (re-runnable; rebuilds `HENRY_4612_MASSING`, runs the lidar check, saves).
Analysis helpers (all read `ref.json` or `src/_pts.npy`): `src/prof.py` (writes `_pts.npy` and prints a 1 m height map),
`src/map.py` (p50/max/min map of a window), `src/prof2.py` (cross profiles), `src/edges.py` (wall extents per strip),
`src/fit.py` (roof planes), `src/lidar_only.py` (classifies every lidar-only verify cell).

## Frame

- World: X east, Y north, Z = NAVD88 − 272.
- Grid G: origin O = (−245.064, 131.335), the OSM SW corner, rotated TH = 4.96° (the OSM S wall bearing; the eave lines
  are straight in G). u = dx·cos + dy·sin (+u = E, toward Zebina Way), v = −dx·sin + dy·cos (+v = N, toward Henry St).
  `G(u, v)` in massing.py converts to world.
- Heights: h = Z − 6.60 (the median bare earth). Grade around the walls is Z 6.27–6.91 (DEM ring); `Z_BASE` = 5.97.
- Elevations: **N = Henry St front** (v 15.40), **E gable = Zebina Way** (u 9.85), **W gable = side yard** (u 0.98),
  **S = rear wing / back yard**.

## Objects (`HENRY_4612_MASSING`, 64 tris, all closed)

| Object | Extent in G | Heights h (Z = 6.60 + h) | Material |
|---|---|---|---|
| `M_Main` | u 0.98..9.85, v 4.45..15.40 | eaves N 6.92 (W)–7.07 (E), S 6.77; ridge v 10.02 / h 10.22 (W) .. v 10.10 / h 10.30 (E) | `MAT_SidingBlueGrey` walls, `MAT_RoofShingle` slopes |
| `M_RearWing` | u −0.70..9.75, v −0.30..5.20 (N end buried in `M_Main` E of u 0.98) | roof across u: 5.74 @ −0.70, 6.02 @ 1.40, ridge 7.33 @ 4.15, 6.70 @ 5.45, 5.90 @ 9.75 | `MAT_SidingBlueGrey`, `MAT_RoofMembraneGrey` |
| `M_Chimney_S` | u 3.45..4.75, v 4.75..5.95 | top 9.45 | `MAT_Brick` |
| `M_Chimney_N` | u 1.75..2.30, v 11.35..12.50 | top 11.00 | `MAT_Brick` |

World corners: main NW (−245.42, 146.76), NE (−236.58, 147.53), SE (−235.64, 136.62), SW (−244.47, 135.85);
rear SW (−245.74, 130.98), SE (−235.32, 131.88); lean-to NW (−246.21, 136.46). Ridge from (−244.95, 141.40) to
(−236.12, 142.25). Chimney centres: S (−241.44, 137.02), N (−244.08, 143.39).

## Lidar measurements (USGS 3DEP 2024 QL1; tables from the helpers)

- **Main roof planes** (`fit.py`, lstsq, chimneys excluded): S slope h = 4.002 + 0.0033u + 0.6202v (308 returns,
  median |res| 0.031 m, 31.8°). N slope h = 16.281 + 0.0168u − 0.6078v (368 returns, median |res| 0.027 m, 31.3°).
  The slopes are clean planes with no dormers and no hips. The gables are true gable ends on W and E.
- **Main walls** (`edges.py`, returns h > 4.5): W min u 0.96–1.14 for v 6..15. The OSM outline has it at 1.53, so the
  model is ~0.5 m W of OSM. E max u 9.55–9.85. N max v 15.23–15.40 for u 1..9. The S eave is at v ≈ 4.45: the main slope
  ends at h 6.8–7.1 and the rear roof below it reads 6.2 at u 7.5–9.5.
- **Rear wing** (`map.py` p50 0.5 m, `prof2.py u 0.5 4`, `fit.py`): S face v −0.30 (min v −0.36..−0.05 per strip).
  Its roof has three parts across u (the v-term is < 0.03 m/m):
  - W lean-to, u −0.70..1.40: h 5.74 → 6.02, shallow, 0.13 m/m.
  - Cross gable, u 1.40..5.45: ridge **N–S** at u 4.15, h 7.33. Its W slope fits h = 5.30 + 0.481u (median |res| 0.014).
    The ridge runs N into the main S slope near v 5.3.
  - E shed, u 5.45..9.75: h 6.70 → 5.90, fitting h = 7.75 − 0.195u (median |res| 0.03).
  - The lean-to (W of the main W wall) ends at v ≈ 5.2. North of it, at u −0.5..1 and v 5..6.5, sits a landing at
    h ≈ 3.3 (side stair / porch to the rear door; not in the massing).
- **Chimneys** (raw returns): S, 18 returns at u 3.54..4.68, v 4.88..5.89, h 9.29–9.54. It rises from the rear wing's
  cross-gable ridge where that meets the main S eave, so it sits on the S slope at mid-length. N, 6 returns at
  u 1.84..2.16, v 11.49..12.41, h 10.84–11.06. It is narrow (~0.55 × 1.1 m), on the N slope 1 m E of the W gable and
  ~1.5 m N of the ridge. Street View shows it above the ridge, toward the W end.
- **Front** (v 15.3..17.0, u 1..9): returns at h 1.8–2.3 are the **shrubs** in the front bed. Street View shows clipped
  bushes; they are below the 2.5 m structure mask and not modelled. There is no awning.

## Imagery survey (Google Maps 3D, 8 headings + top-down, and Street View Nov 2024; reference only)

- **N (Henry St) front:** two storeys, three bays. The **entrance is the E bay**: a panelled door with a transom and a
  small flat hood/canopy on brackets. A short stoop of about 4–5 steps with a black iron handrail runs down to the
  sidewalk, plus a small landing. The house number "4612" is on the transom/door head. Ground floor: the door (E) plus
  one or two tall 2-over-2 windows. Upper floor: three evenly spaced tall windows. Windows are cream-framed with
  plain head casings.
- **N eave:** a wide cream frieze board / box cornice runs along the N eave. The roof edge has a small overhang.
- **Siding:** narrow horizontal clapboard, slate blue-grey, `MAT_SidingBlueGrey` (0.25, 0.33, 0.36). Cream trim on the
  corner boards, window casings and frieze. The 3D tiles show the rear wing's siding slightly lighter/bluer; the facade
  pass can split it if wanted.
- **First floor:** about 0.6–0.8 m above the sidewalk (the stoop), with a stone/painted foundation band below the siding.
- **E gable (Zebina Way):** a full gable end with windows on both floors and one in the attic gable. In the 225°
  oblique, steps/stair sit at the NE corner near the alley.
- **W gable (side yard):** facing the 4 m gap to the corner building. Windows on both floors. The N chimney is on this end.
- **Rear wing:** lower and two-storey, blue siding, grey low roofs (`MAT_RoofMembraneGrey`; could be rolled roofing or
  shingle). The back yard is to the S.
- **Floor heights (estimate):** grade 6.6. First floor ≈ +0.7. The N eave sits at h 6.9–7.1, which gives two storeys
  of ~3.0 m with a ~0.3 m frieze. Rear wing eaves are at h 5.7–6.0.

## Verify (`node scripts/hero.mjs verify henry_4612 --accept-iou "..."` → `hero/verify.json`, ok)

- `roof_residual_median_abs` **0.143** (target ≤ 0.15) and `roof_residual_p95_abs` **0.279** (≤ 1.0).
  `roof_bias_median` −0.129, from the 1 m max-surface DSM on a 0.62 slope. Only 22 cells are compared, because the
  flat-cell filter drops sloped cells.
- `cells_model_only_beyond_1m` **0**. `model_max_z` 17.60 (chimney N) vs `dsm_max_in_footprint` 17.41.
- `iou_lidar_tolerant` **0.732**, **waived** with the reason recorded in verify.json. `src/lidar_only.py` classifies
  all 70 lidar-only cells:
  - 58 are tree canopy, with p90–p10 spread 1.7–9.8 m. These are the trees W and SW of the rear wing at u −6..1 and
    v −5.4..5.1, including the detected tree t738 (h 16, r 4.4). The Google 3D views show trees there.
  - 7 are smear off the E eave of the neighbour way/173057992 at u ≈ −4 (across the side yard).
  - 5 are across Zebina Way on the INI lot / Henry St at h 2.6–3.7 (vehicles / an enclosure).
  - None is part of this house.
- `iou_osm` 0.892: the OSM outline is ~0.5 m off to the E and misses the lean-to's W extent.

## Not modelled in the massing (for the facade pass)

- The front stoop, steps, handrail and door hood (NE). The side landing/stair W of the main block (u −0.5..1,
  v 5..6.5, top h ≈ 3.3). Any rear steps.
- Eave and rake overhangs and the cornice/frieze trim. The massing eave line is the lidar edge, so trim should be
  added on the walls, not pushed outward.
- The front shrubs and the trees (landscape).

## Uncertainties

- The exact window count on the ground floor and on the rear wing comes from obliques at ~20 m and one Street View
  frame. Check the ground-floor bays before modelling them.
- The rear wing's roofing material (low-slope grey) is unclear.
- "Retail with apartments over" is the CMU listing. Street View shows no storefront glazing; the front reads residential.

## Facades (`src/facades.py`, facade pass 2026-12-11)

`src/facades.py` re-runs `massing.py` (no verify / save) and rebuilds every other child collection of `HENRY_4612`:
`_FACADE_N/E/S/W`, `_ENTRY`, `_PORCH`, `_ROOFS`, `_TRIM_DETAIL` and `_SIGN_DETAIL`. It then adds box UVs (1 unit = 1 m),
runs the lidar check and saves. Backups: `src/massing_prefacades.py.bak` and `src/_pre_facades.blend.bak`.

**Massing change (lidar fit unchanged):** Street View shows the W "lean-to" strip (u −0.70..0.98) is an **open
two-level wooden porch**, not a room. `M_RearWing` now starts at the main W wall line (u 0.98). The lean-to roof is
kept as `M_PorchRoof`, a 0.18 m slab with the same top surface. The massing is 76 tris.

- Every wall gets a clapboard skin 0.08 m proud of its massing face, with the openings recessed back to the glass at
  0.02 m. Lap lines are a 12 mm lip (front face plus shadowed underside) every 0.13 m, broken around casings and
  fixtures.
- **6698 triangles**, 24 objects, 11 materials:
  - from the massing: `MAT_SidingBlueGrey`, `MAT_RoofShingle`, `MAT_RoofMembraneGrey`, `MAT_Brick`
  - shared values: `MAT_Glass`, `MAT_TrimDark`, `MAT_TrimWhite`, `MAT_Concrete`, `MAT_DoorRed`, `MAT_DoorGreen`
  - new: `MAT_TrimCream` (0.66, 0.55, 0.30), the buff/cream trim
  - The pack regroups these into ≤ 8 meshes.
- `hero.mjs stats`: ok. SHADOW 76 / 3000, COLLIDER 3435 / 16000.
- Laps, casings, sashes, brackets, rails, the awning frame, roof overhangs and fascias are `cm_collide = 0` detail.

**Street View (reference only, nothing saved):**
- Nov 2024, pano `6Hh7qyQp7shX-WnJcf_mdw` (Henry St), heading 185, pitch 0: the N front head-on.
  - `src/sv_front.py` / `src/svcal.py` fit the camera on the wall corners, and u comes from that fit.
  - The corner fit alone makes the door 2.4 m tall and the eave h 7.9, so heights use an affine fix on the wall plane.
    It is anchored on the door sill (h 0.85: a landing plus 4 steps of 0.186 down to the sidewalk at −0.10) and the
    soffit (h 6.75). Window widths are scaled by the same factor (0.815).
- Nov 2024, Henry St at Zebina Way, heading 225: the E gable and NE corner.
- Nov 2024, pano `oNHbHq2-uvP1mKDS43s1xw` (Henry St W), headings 140 / 125: the W gable. `src/sv_west.py` puts the
  upper windows at v ≈ 9.9 and 7.8.
- Nov 2020, Zebina Way S of the house, headings 290 / 310: the rear wing's E wall and S face, and the porch.
- I compared these with `render_view.py` EEVEE renders from the same spots, with the eye 1.6 m over the DEM:
  `renders/facades/fac_front.png`, `fac_ne.png`, `fac_w.png`, `fac_rear.png`, `fac_rear2.png` and `fac_entry.png`.
  Bays, openings, the entrance, the stoop, the trim colours, the porch and the rear details match.

**What is modelled:**
- **N front:** upper floor, three 1-over-1 windows at u 8.45 / 5.72 / 3.12 (glass 0.84 wide, h 4.65–6.20). Ground
  floor, the two W bays (h 1.78–3.48). Each window has white sashes, cream casings with a head casing and cap, and a
  thick sill.
- **Entrance (E bay):** opening u 7.66–9.26, h 0.85–3.35.
  - Inside it: the coral-red leaf with a big glass panel, dark sidelights over cream panels, a transom, and the house
    number board `SIGN_2` = "4612".
  - Around it: cream pilasters with plinths, an entablature (to 3.72) and a cornice cap (to 3.80).
  - An empty metal awning frame (side bars, a front bar and two tension rods) projects 1.05 m.
  - Concrete stoop: a landing at 0.83 (v to 16.60), then 4 steps of 0.186 to v 17.72. Black iron rails on both sides
    have a top rail, a bottom rail and balusters every 0.12 m.
- **Trim:**
  - A wide cream frieze from h 6.45 up to the eave soffit.
  - Eave and rake overhang slabs continue the lidar planes past the massing edge: 0.22 m on the N and S eaves, 0.20 m
    on the rakes. Their undersides are cream soffits, with a cream fascia.
  - Cream rake frieze boards on both gables, and a ridge cap.
  - Italianate brackets at the front eave corners, at the gable eave corners and mid-rake.
  - A black base band to h 0.45 (0.40 on the rear wing).
  - Blue-grey corner boards (Zebina Way close-up: not cream).
- **E gable:** blank on both floors (NE view), with one attic window under the apex (h 7.55–8.35).
  - Rear wing E wall: an upper window near the SE corner (v 0.75), and a stacked upper/lower pair near the junction
    (v 3.70).
  - A junction board covers the 0.10 m step between the wing (u 9.75) and the main wall (u 9.85).
- **Rear wing S face (Nov 2020):**
  - The cross gable has cream rake boards and one small upper window (u 3.0, h 4.15–4.85).
  - The teal panelled door (`MAT_DoorGreen`, u 5.75–6.65) sits on the base band.
  - A white downspout at u 5.42.
  - **`SIGN_1` "BOOKS"**: a white panel (u 8.15–8.80, ~2.1 m tall) with a black frame and stacked letters
    (`"B\nO\nO\nK\nS"`).
  - The main S wall shows as clapboard strips between the rear roofs and the S eave.
- **W gable:** the attic window, two upper windows (v 9.9, 7.8) and a dark downspout near the NW corner. The ground
  floor is blank (bushes; not seen).
- **Rear porch:**
  - White posts at the outer corners.
  - A grey deck at h 3.30, the level of the lidar landing, running from the rear wing's S face to v 6.50.
  - A white rail with balusters on the W, S and N sides.
  - An exterior stair of 17 risers (0.184) descending N along the main W wall to grade at v 10.5, with stringers,
    treads and an outer handrail.

**ASSUMED (not seen):**
- The porch's deck extent under the roof and the stair geometry (only the stair's upper part and the deck rail show).
- The two porch doors into the wing (W wall, v 1.6 ground and v 3.6 upper).
- The ground floor of the W gable and of the rear wing's S face W of the door (a car blocks it).
- Window sizes on the rear wing.

**For the integrate step (shared file, not edited here):** the hero sign default draws light letters with no
background, so on these light panels the wording would not show. `data/signs.json` needs:
- `heroes.henry_4612.SIGN_1`: `{"style": {"colour": "#111111", "font": "sans-bold"}}` (black on the white panel)
- `heroes.henry_4612.SIGN_2`: `{"style": {"colour": "#2a2418"}}` (dark numerals on the cream board)
- The BOOKS panel was seen in the Nov 2020 imagery only (the newest Zebina Way capture). It may since be gone.

**Verify after the facades** (`hero.mjs verify --accept-iou`, ok, gate_missed []):
- `roof_residual_median_abs` 0.143, p95 0.279, `cells_model_only_beyond_1m` 0.
- `iou_lidar_tolerant` **0.7548**, up from 0.7318 because the porch deck covers 6 lidar-only cells. Waived with the
  updated reason; `targets_missed` lists only this.
- `cells_lidar_only_beyond_1m` 64, `iou_lidar` 0.628, `model_max_z` 17.65 (the N chimney cap) vs DSM 17.41.
