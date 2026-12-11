# University Square: notes for the facade pass

OSM way/167499007, slug `university_square`, collection `UNIVERSITY_SQUARE`. **Not CMU (cmu:false).**
OSM tags: name "University Square", building=apartments, building:levels=10, addr 4615 Fifth Avenue, roof flat.

## Identity (confirmed)
- Google Maps 3D (top-down and obliques from S and N, Dec 2026) shows this exact plan: a red-brown brick
  double-"H" apartment block on the north side of Fifth Ave, between N Craig St (west) and N Neville St
  (east). Fairfax Apartments is across Fifth to the south, Park Plaza Condominiums to the north, and St Paul
  Cathedral to the SW.
- Listings (apartments.com "University Square #1", Zillow/highrises.com) give the address **4625 Fifth Ave,
  Pittsburgh PA 15213**: 9 storeys, built 1957, 125 units, condominium. OSM says 4615 and 10 levels. The
  lidar height (roof 25.3 m above the Fifth Ave grade) fits **9 storeys** plus a parapet. The architect was not found.
- Sources for the manifest:
  https://www.apartments.com/university-square-1-pittsburgh-pa/7d3gxlw/ ,
  https://www.zillow.com/b/4625-5th-ave-pittsburgh-pa-5Yy8WQ (Google imagery is reference only).

## Frames
- Plan frame TH = 5.51 deg CCW from east: `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`.
  +u = ENE along Fifth Ave; +v = NNW, away from Fifth. **The south faces (-v) face Fifth Ave.**
- NE arm grid PHI = 15.8 deg from (u, v): `s = u cos PHI + v sin PHI`, `t = -u sin PHI + v cos PHI`.
  Arm walls: north t = 365.35, south t = 351.92, east end s = -67.06. Arm corners in (u, v):
  SW (-182.91, 313.98), SE (-160.35, 320.36), NE (-164.00, 333.29), NW (-196.36, 324.13).
- All numbers below are (u, v) in metres unless noted; z is Blender Z (NAVD88 - 272).

## Massing (`src/massing.py`, re-runnable; `_plan.json` holds every plan polygon in (u, v))
| Object | What | Plan | z |
|---|---|---|---|
| `M_Body` | whole 9-storey block (one closed prism, 30-vertex outline) | see below | base 4.15 → roof 32.56 |
| `M_Parapet` | 0.35 m ring on the whole outline | outline | 32.22 → 32.99 (coping) |
| `M_Firewall_W` | full-height fin wall, west end block / bar joint | u -263.7..-263.0, v 276.75..298.22 | → 33.72 |
| `M_Firewall_E` | full-height fin wall, east end block / bar joint | u -165.7..-164.85, v 276.68..298.35 | → 33.73 |
| `M_Chase_WN` | 0.55 m deep chase on the W block's north face | u -267.6..-263.7, v 297.63..298.22 | → 31.45 |
| `M_Podium` | one-storey deck (garage?) in the NE re-entrant | E leg east wall → arm (gap) → east line | → 10.58 |
| `M_PH_W` (+`_Lift`, `_North`, `_South`) | west stair/elevator penthouse group | u -245.4..-239.15, v 286.0..292.45 | 38.28 (lift 40.59; low rooms 34.43 / 35.55) |
| `M_PH_E` (+`_Lift`, `_EastWall`, `_West`) | east stair/elevator penthouse group | u -189.2..-183.2, v 286.05..293.55 | 37.91 (lift 41.57; strip 39.45; low room 35.55) |
| `M_Vent_*` | three small roof hatches | arm (-183.6, 318.8), S leg W (-240.2, 268.4), bar (-221.4, 287.2) | ~33.5 |

Outline pieces (each wall sits on its own robust lidar fit; spread between slices was ≤ 0.15 m):
- **Main bar** v 280.61 (S face) .. 294.20 (N face), u -263.0 .. -165.7.
- **West end block** u -273.66 .. -263.0, v 277.16 .. 297.65: it stands 3.4 m proud of the bar on both faces.
- **South leg W** u -245.69 .. -232.12, south end v 261.03. **North leg W** u -245.64 .. -232.11, north end v 308.36.
- **South leg E** u -196.38 .. -182.89, south end v 261.16. **North leg E** u -196.36 .. -182.91, runs into the arm.
- **East end block** u -165.7 .. -154.91, v 277.27 .. 297.52.
- The **gap** between the podium (t 348.97) and the arm's south wall (t 351.92) is open to the ground (no returns).
- Courtyards: two south courtyards open to Fifth Ave (between W block and S leg W, between the S legs, and
  S leg E to E block), and two north yards (one between the N legs is a surface car park, seen with cars in the imagery).

## Heights and floors
- Grade: ~8.4 at the W block (N Craig St side, uphill), ~7.4 along the south courtyards and the north yard,
  ~6.9 at the S leg E tip, ~5.3 at the E block / podium and ~5.0 at the arm's east end (N Neville St is downhill).
  The base is one flat plane at 4.15; the facade pass should start walls at the local grade.
- Roof field 32.47–32.59 (median 32.52; W block 32.59, east half 32.48). Parapet coping ~32.95 (edge points 32.9–33.0).
- **9 storeys**: roof 32.52 − grade ~7.4 = 25.1 m → about 2.75 m floor-to-floor, with a ~3.0 m ground floor
  (suggest floors at grade + 3.0 + n × 2.75, with the top floor ceiling at ~32.2). On the downhill east and
  NE (grade 5–5.5) there is ~2 m more wall. Expect a taller base or an exposed basement storey under the
  E block and the arm, plus the podium.
- Podium deck 10.54 (4.5–5 m above the NE grade). It's flat with cars likely parked on it: imagery shows cars on decks/lots behind the bar.

## Materials (imagery)
- All elevations: **red-brown face brick** (`MAT_BrickRed`), punched windows in regular vertical stacks
  (1950s slab, light/white aluminium sash). There are no curtain walls.
- Leg ends facing Fifth Ave (S ends of both south legs) and some returns show **stacked balconies / loggias**:
  a vertical strip per floor with light-coloured rails. The lidar shows no projecting balconies (no returns
  0.3–2.5 m outside any wall at mid height except tree crowns, `src/wall_objects.py`), so treat them as **recessed
  loggias** or very shallow balconies.
- Roofs: dark membrane (`MAT_RoofMembraneDark`), with light concrete/stone coping (`MAT_Concrete`).
- Penthouses: same red brick, flat tops.

## Entrances (to confirm in Street View during facades)
- Most likely main entrance: the **middle south courtyard** off Fifth Ave (between the two south legs,
  bar S face around u -214, v 280.6). It's the symmetric centre of the plan. Small tree crowns stand at
  (-230, 268) and (-214, 268) in that courtyard. No canopy shows in the lidar (a canopy over ~3 m would have shown).
- Secondary doors are likely on the W block (N Craig St, a low 1.5 × 8 m hedge/planter strip along its west
  wall at u -276..-274.5, v 279–287, z ~10.8) and toward N Neville St / the podium.

## Lidar check (`node scripts/hero.mjs verify university_square`)
- roof_residual median 0.05 m, p95 0.22 m, bias +0.03; cells_model_only_beyond_1m **0**; model max z 41.57 vs DSM 41.65.
- iou_lidar_tolerant **0.8875** (iou_osm 0.945). All **516 lidar-only cells lie outside the OSM outline**, within its 6 m buffer.
  The one exception is a DSM-smear cell on the podium/arm gap edge, and the raw points there show the gap is empty.
  `src/lidar_only.py` classifies them from the raw points: 246 multi-return tree crowns, 96 mixed, and 85
  with no class-1 points (DSM edge smear next to the roof corners and fin walls). The remaining 95 "flat" cells
  are the low round crowns of small courtyard and street trees (3–4 m crowns at z 10–14, see `renders/zoom_sw_low.png`)
  plus the hedge strip on the W side. All of them are vegetation, and the masked tolerant IoU is 1.0. **Proposed waiver** for `--accept-iou`:
  "All 516 lidar-only cells are vegetation outside the OSM outline (SW courtyard tree group to z 25, street and
  courtyard trees along Fifth Ave and N Neville St, the hedge on the N Craig St side), checked against raw points
  (src/lidar_only.py, renders/zoom_*.png); 0 model-only cells, roof median 0.05 m, p95 0.22 m."
- The worst roof cells are the two 0.7 m fin walls (model 33.73 vs DSM 32.5). The 1 m DSM misses them, but the
  raw points put their tops at 33.69 (`src/roof_objects.py`-style fits in the massing docstring).

## Helper scripts (`src/`)
`lidar_grid.py` (writes `_pts.npy` in (u, v, z), ASCII map), `heightmap_png.py` (renders/heightmap*.png),
`zoom_png.py` (zoomed point maps), `fit_edges.py` (wall profiles), `roof_objects.py` (penthouse boxes),
`wall_objects.py` (balconies / chases), `lidar_only.py` (verify cells classified).

## Uncertainties
- The architect is unknown. The 1957 build date comes from listings only.
- Exact entrance locations and canopy forms need Street View. The Chrome survey was cut short because another lane was
  driving the shared Chrome tab. I covered top-down, an oblique from the S and an oblique from the N. The E and W obliques were not taken.
- Podium use (garage vs. plant room) and its north/west walls under the arm are unconfirmed.
- The roof-points mask fit the end-block returns to the fin walls' outer faces. The fins themselves are about 0.7 m thick.

## Facades (pass 2, `src/facades.py`, re-runnable; keeps `UNIVERSITY_SQUARE_MASSING` untouched)
Street View checked this time (reference only, nothing saved). Fifth Ave Sep 2026: panos g5rL1jZ3 (middle courtyard),
GXSruw2I (E courtyard and the entrance walk), 9fhoiEGP (W courtyard, W leg end). N Craig St Nov 2024: pano Yx7yemUx
(W block W face). N Neville St Mar 2025: pano EbdhVLvO (E block E face, podium, lettering, garage).
- **Method** (as fairfax_apartments): every exposed band of every massing face gets a brick skin 0.10 m proud with
  0.08 m punched reveals. A body face that a fin wall backs is skinned by the fin itself, so no faces overlap.
- **Storeys:** 2.65 m floor-to-floor. Window rows: floors 2–9 sills at 11.30 + 2.65 k (1.40 m tall), the raised
  ground floor at 8.65, and a basement row at 6.00 where the grade allows (downhill east). Balcony floors are at 10.45 + 2.65 k.
- **Materials:** `MAT_BrickRed` walls. `MAT_CastStone` is the light base storey (up to 11.12) on every face that looks
  onto Fifth Ave or into the three south courtyards. Leg ends have a blank base except for one steel door. The faces on
  Craig, Neville and the north have brick down to grade. `MAT_GlassDark` windows; `MAT_WhitePanel` sash frames (pairs = two side-by-side
  sashes, singles = one, with a meeting rail), balcony rails and the garage door; `MAT_MetalPanel` steel doors, AC
  sleeves, louvres, lamp and roof fans; `MAT_Concrete` sills, copings, balcony slabs, landings.
- **Window columns** (Street View): the W block W face and the E block E face are single, pair ×4, single. The leg ends
  are pair-pair-single-single from W to E on the E leg, mirrored on the W leg. Every other face alternates pair and single
  at about 3.3 m. The W block W face (Craig St) has no ground-floor windows; there are grilles under the floor-2 row.
- **Balcony stacks:** six of them, floors 2–9, in the inner corners of the bar's courtyard faces: W court u -262.75..-259.75
  and -248.94..-245.94, middle court -231.87..-228.87 and -199.63..-196.63, E court -182.64..-179.64 and -168.95..-165.95.
  Each has a concrete slab, white picket rails, and a glazed door and window behind. They are modelled only **0.30 m**
  deep, because the lidar shows no returns more than 0.3 m out of the walls. In Street View they read about 1 m deep and
  partly recessed. Only the two in the middle courtyard are clearly seen; the other four are assumed by symmetry and from distant views.
- **Roofs:** concrete copings over every parapet, fin and penthouse; steel doors on the S faces of both stair
  penthouses; louvres on the lift overruns; eleven small roof fans; hatch lids on the three massing vents.
- **Signs:** `SIGN_1` "UNIVERSITY SQUARE NO. 1" / "DELIVERY ENTRANCE" (raised steel letters on brick, E block E face).
  `SIGN_2` "4625", the plaque beside the delivery door. Both panels use the brick material so only the letters show.

## Entrances (coordinates (u, v) → world (x, y); sill = Blender Z)
| Entrance | Where | (u, v) | world (x, y) | sill |
|---|---|---|---|---|
| **Main** (storefront: sidelight, pair of glass doors, sidelight, transom; cast-stone surround, "UNIVERSITY SQUARE" `SIGN_3`, lamp) | W courtyard, bar S face in the corner with the W leg, under the W-court E loggia stack (export pass, review defect 1) | (-248.0, 280.6) | (-273.6, 253.5) | 7.31 |
| Secondary (dark glazed single door + three tall glazed panels with sconces) | middle courtyard, E leg W face 2.4 m S of the bar corner; the "4615" walk (export pass, review defect 2) | (-196.4, 278.2) | (-223.7, 257.9) | 7.37 |
| Service door (grey steel) | E leg S end (Fifth Ave), near its E corner | (-184.2, 261.2) | (-208.4, 242.3) | ground + 0.03 (~6.8) |
| Delivery entrance (steel) + lettering + lamp + "4625" | E block E face, N Neville St, near the S end | (-154.9, 279.3) | (-181.0, 263.1) | 5.88 |
| Garage (white sectional overhead door, 4.8 × 2.45 m) | E block E face, N Neville St, near the N end | (-154.9, 293.95) | (-182.4, 277.7) | 5.44 |
Every door sits on a concrete landing at its sill, with steps down to the lowest ground in front when the drop is
more than 0.2 m (all risers ≤ 0.30 m). Stair-penthouse roof doors are at the roof (32.58).
Not seen, and not modelled: doors in the W and E courtyards (dark openings show under the balcony stacks there and could
be side entrances), the rear (north) yard doors, and the Craig St side.

## Landscape hand-off
- Middle courtyard: the lawn, the concrete walk from the Fifth Ave sidewalk (about u -201, v 252) to the main entrance
  (u -198.4, v 279), the black lamp post with the "4615" sign at the walk (about u -197, v 266), and the clipped shrubs and
  small trees along the base.
- W and E courtyards: lawns, hedges and the tree group (the SW tree group is the IoU miss).
- N Craig St: the hedge/planter strip along the W block (u -276..-274.5, v 279–287) and the driveway into the north yard
  north of the W block (yellow bollards), plus the north-yard surface car park between the north legs.
- N Neville St: the concrete apron and the parking strip in front of the delivery door and garage (about u -150..-153,
  v 277–297), and the grass strip and AC condensers in front of the podium.

## Facade check
- Renders (`renders/review/sv_mid.png`, `sv_east.png`, `sv_craig.png`, `sv_neville.png`, EEVEE, eye 1.6 m above
  `REF_terrain`) at the Street View pano positions match the panos: courtyard balcony stacks, the cast-stone base,
  leg-end columns, Craig's 6 × 8 grid, Neville's 10 rows with the garage and the two-storey brick podium.
- `hero.mjs stats`: **42,698 tris**, 7 materials, shadow 544, collider 15,397 (budget 16k, ok).
- `hero.mjs verify`: no regression. Roof median 0.05, p95 0.22, bias +0.03; model-only cells 0; tolerant IoU 0.8927
  (was 0.8875); iou_osm 0.938; max z 41.63 vs DSM 41.65. The IoU gate still needs the vegetation waiver (above).
- **Uncertain:** whether the balconies are recessed (depth); the windows on the rear (N) faces, which come from the
  pattern and were not seen; the exact base-storey window sizes; the podium's use (Neville shows windows in two rows and a louvre).

## Export pass (pass 4) changes
`src/facades.py` (backup of the pass-2 script: `src/facades_preexport.py.bak`); the massing is unchanged.
- Main entrance moved to the W courtyard (table above); the middle-court bar face now has a 1.5 m dark window and a
  grilled small window under the E stack, and the door is on the E leg's W face (columns there: 3 singles from the corner).
- Loggias: brick cheeks 0.25 x 0.32 m (cast stone across the base) either side of each stack, concrete head slab at
  31.45-31.65, full-height glazing slab to slab; over the main entrance the stone surround (to 11.14) is the floor-2 parapet.
- Fin walls `MAT_CastStone` (light plain wall; the W fin is assumed the same as the E one: only its light top was seen).
  The W fin / chase N skins no longer overlap at their seam.
- `SIGN_1` 2.30 x 0.24 m at 8.32-8.56 between the window rows, the lamp under it, `SIGN_2` "4625" beside the lamp,
  delivery door 2.05 m. `SIGN_3` "UNIVERSITY SQUARE" on the main-entrance surround.
- No reveal floor under sills / thresholds (no sill z-fighting); 0.12 m cast-stone ledge at the base-storey top on
  every court face; 32 small roof vent caps; no AC sleeves over the Craig St grilles.
