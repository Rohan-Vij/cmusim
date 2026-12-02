# Morewood E-Tower: massing notes (pass 1, for the facade pass)

OSM `way/1002531075`, slug `morewood_etower`, collection `MOREWOOD_ETOWER` > `MOREWOOD_ETOWER_MASSING`.
Address 1060 Forbes Ave (OSM tags). First-year residence hall (209 beds, floors 3-7 residential, lounges on each
floor); also holds University Health Services and Counseling & Psychological Services. Joined to Morewood
Gardens by a breezeway on its north side. No air conditioning, so expect operable windows and no rooftop chillers.

Massing script: `src/massing.py` (re-runnable, saves the .blend). Lidar helpers: `src/lidar_probe.py`
(`box|prof|grid|dem|fp|boxes`), `src/edges.py`, `src/edgefit.py` (wall lines), `src/verify.py` (kit verify plus a
split of lidar-only cells into trees, neighbour roofs and anything left).

## Frame

Building grid G: `u` runs along TH = -24.0 deg (CCW from east, so ESE, parallel to the long bar) and `v` is
90 deg further (NNE, toward Morewood Gardens). `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`.
Wall-line fits on the raw lidar give slopes of 0.0-0.15 deg in this frame, so the walls are square to G.

Faces:
- **N (v+, faces NNE, bearing 66)**: the courtyard side, with the Morewood Gardens breezeway.
- **S (v-, faces SSW, bearing 246)**: toward Forbes Ave. The leg projects from this face.
- **W (u-, faces WNW, bearing 294)**: toward Morewood Ave, which runs NNW-SSE just west of the building.
- **E (u+, faces ESE, bearing 114)**: toward the trees and the Morewood Gardens wings.

Grade is flat: DEM 10.5-10.75 all round, so ground floor = 10.6. Volumes start at ground_min - 1 m (about 9.5).

## Volumes (all lidar-derived; OSM sits ~0.3-0.6 m -u and ~0.8 m +v of the lidar edges, and the lidar wins)

| Object | Plan (G) | World corners (x, y) | Top | Notes |
|---|---|---|---|---|
| `M_Main` | L shape: bar u 139.7-163.8 x v 74.45-87.30, plus leg u 147.0-160.95 down to v 62.4 | bar NW (163.13, 22.93), bar SW (157.90, 11.19), leg SW (159.67, -2.79), leg SE (172.42, -8.46) | 30.95 | roof deck median 30.93 |
| `M_BarMid` | u 163.8-183.1, v 73.85-87.62 | | 30.95 | Both long faces stand 0.4-0.6 m proud of the west part in the per-metre lidar edges (S 73.8-73.95 against 74.45; N 87.55-87.75 against 87.25-87.35). It may be a slightly deeper middle section, or the window bays/fins may project. The facade pass should check this in Street View. |
| `M_BarEast` | u 183.1-188.25, v 74.30-87.10 | NE (207.40, 3.00), SE (202.20, -8.69) | 30.95 | end bay, flush with the west part within 0.2 m |
| `M_LegBay` | u 152.6-159.9, v 60.1-62.45 | (163.85, -7.16), (170.52, -10.13) | 31.05 | Narrower bay projecting 2.3 m from the leg's Forbes face. Its roof is 30.7-31.1 with no parapet: a stair or entrance bay. It runs full height, with a vertical window strip in imagery. |
| `M_Penthouse` | u 149.9-160.4, v 78.0-87.3 | centre (175.35, 12.40) | 35.75 | Brick mechanical/elevator penthouse, flush with the N wall, with small windows. Deck 35.65, rim 36.0. |
| `M_ElevOverrun` | u 155-157, v 78-80 | | 36.50 | lidar 36.4-36.5 at the penthouse's south edge |
| `M_VentBar` | u 172-173, v 80-81 | | 32.10 | small roof vent/hatch |
| `M_VentLeg` | u 153.3-154.7, v 70-72 | | 32.05 | small roof vent/hatch on the leg (imagery: white box) |

Overall size: the bar is 48.6 m (u) x 12.85-13.8 m (v), and the leg adds 13.95 m x 12.0 m (plus the 7.3 x 2.3 m
bay). The roof deck is 20.3 m above grade and the penthouse top is 25.1 m above grade.

**Parapet** (facade pass, not in the massing): a continuous parapet/coping runs round the whole main roof. Its top
is 31.85-31.93 (0.9-1.0 m above the deck) and the lidar band is ~0.6-1 m wide. On the leg's W and E sides the
parapet band sits at u 147.8-148.3 and 159.8-160.3, with a 31.0 ledge outside it to the wall line (147.0 / 160.95).
That points to a lower coping or ledge on the leg's side walls; check it in Street View. The penthouse rim is
~0.3 m above its deck. The leg bay has no parapet.

## Facades (imagery: Google Maps 3D obliques, 2026; reference only, not saved)

The building is a 1960s-style brick slab. The walls are dark red-brown brick (`MAT_BrickRed` 0.45, 0.20, 0.15).
Windows sit in **continuous vertical cream/off-white bays** running from the 2nd floor to the roof. Each bay has a
pair of windows per floor stacked over light spandrel panels (`MAT_Trim` cream, glazing `MAT_Glass`), with brick
piers between the bays. The parapet coping is light (concrete or stone).

- **S face of bar, E of the leg (u 161-188)**: 7 window bays, evenly spaced at roughly 3.5-4 m. The east end
  has plain brick before the corner.
- **N face (u 139.7-188.25)**: about 10-11 window bays along the full length, the same module. The penthouse
  brick wall rises flush above the parapet over u 149.9-160.4.
- **W end (u 139.7)**: plain brick with one central window bay (v ~79-83). The ground floor has larger openings.
- **E end (u 188.25)**: plain brick with one central vertical window strip.
- **Leg W face (u 147.0)**: about 3 window bays.
- **Leg S (Forbes) face**: the projecting `M_LegBay`, with a single central vertical window strip, and brick
  returns either side (u 147.0-152.6 and 159.9-160.95).
- **Leg E face (u 160.95)**: window bays, mostly hidden by a large tree in imagery.
- **Ground floor**: health-services frontage with larger windows and doors. The main residential entrance faces
  the breezeway and courtyard (N side, toward Morewood Gardens' "Front Door"). Exact door positions are
  **unverified**, so the facade pass should use Street View on Morewood Ave and Forbes Ave.

**Floors**: 7 storeys above grade. Housing publishes plans for floors 3-7 (residential), and floors 1-2 hold
UHS/CaPS. 20.3 m deck height / 7 is about 2.9 m floor-to-floor; a slightly taller ground floor (~3.3-3.6 m)
with ~2.8 m typical floors fits. Read the window rows in Street View to fix the sill heights.

## Roof

The roof is a grey membrane (`MAT_RoofMembrane`) with a few small vents. There is no visible rooftop
mechanical plant apart from the penthouse, the overrun and the two vents.

## Lidar check (src/verify.py, `node scripts/hero.mjs verify morewood_etower`)

- `roof_residual_median_abs` 0.02 m, `roof_residual_p95_abs` 0.15 m, `cells_model_only_beyond_1m` 0: targets met.
- `iou_lidar_tolerant` 0.736, which misses both the gate and the target. Every miss is someone else's structure,
  and the raw points confirm it:
  - 241 of the 350 lidar-only cells are tree crowns (in-cell point std >= 0.3 m). The big trees are SE of the
    leg (20-24 m), N/NE (15-18 m) and along Forbes.
  - 67 smooth cells fall inside the OSM Morewood Gardens footprint, which abuts the N wall at v 87.9.
  - Most of the other smooth cells sit at v 88.5-94 along the N side. The largest is a flat 4.3 m-high roof
    (z 14.9) at u 138-152, v 90-95: Morewood Gardens' low wing west of its OSM outline. The raw points show a
    2.5 m **gap with no returns** (v 87.5-89.9) between the E-Tower's N wall and these roofs, so they are
    separate structures.
  - A few small 2-3.5 m objects are at grade: at the leg's SE corner (u 161-164, v 60-62.5, z ~13.5-14), SW
    of the leg (u 141-145, v 62-66) and E of the bar (u 191-193). These may be canopies, sheds or shrubs.
    They are unverified and not modelled.
  - Excluding trees and neighbour footprints, tolerant IoU is 0.959, and every remaining smooth lidar-only cell
    lies >= 1.5 m outside the walls.
  - The export step needs `--accept-iou "lidar-only cells are tree crowns and Morewood Gardens' low
    breezeway/wing roofs north of the bar (separated from the N wall by a 2.5 m return-free gap); excluding trees
    and neighbour footprints IoU_tol = 0.959, model-only = 0"`.
- Triangles: 112. Shadow proxy 112 tris and collider 112 tris, both within budget.

## Sources

- CMU Housing, E-Tower page: https://cmu.edu/housing/our-communities/residences/etower.html (209 residents,
  floors 3-7 plans, breezeway to Morewood Gardens, no A/C).
- CMU Piper 2020, housing master plan: https://www.cmu.edu/piper/stories/2020/march/housing-master-plan.html
  (E-Tower holds UHS; renovation adding a commons, planned for fall 2025).
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024), via ref.json.
- Google Maps 3D obliques (headings 21, 111, 246, 291, 336), used as reference only.

## Uncertainties

- The construction year and architect were not found in published sources (likely 1960s, built with or after
  Morewood Gardens; **unverified**).
- It is unclear whether `M_BarMid`'s 0.4-0.6 m extra depth is a true wall offset or projecting window bays/fins.
- The leg side ledge (31.0, outside the parapet) and the exact ground-floor entrances need checking.
- The 2025 renovation (the commons) may have changed the ground floor or breezeway. The 2024 lidar predates its
  completion.

## Facades (pass 2)

Script: `src/facades.py` (re-runnable; it clears and rebuilds its own collections, reads every wall line from the
massing objects and never edits `_MASSING`, then saves). Run it after `massing.py`, and again after any massing fix
(REVIEW #5-#7), so the skin follows the new walls:

    blender -b blender/morewood_etower.blend --python blender/reference/morewood_etower/src/facades.py

The first facade attempt wrote the script but never saved it into the .blend (REVIEW.md "Headline"). It was run and
saved for the first time on 2026-12-01 at 19:30, after a reboot.

Collections under `MOREWOOD_ETOWER`: `_FACADE_S`, `_FACADE_N`, `_FACADE_W`, `_FACADE_E` (window bays, floor-2 box
windows, concrete base course with its openings, canopy; these collide), `_WINDOW_DETAIL` (sashes, frames, AC units,
door frames, floor-2 pairs; `cm_collide = 0`) and `_ROOFS` (`ROOF_Parapets`: parapet ring and coping, leg-side
cornice, penthouse rim, roof-access door).

**Street-level evidence** (Google Street View, viewed only and never saved; see the `facades.py` header): Forbes Ave
Nov 2024 (panos at local (162, -45), (153, -45), (195, -45)) and Morewood Ave Sep 2023 (pano at (147, 17)).

What was modelled:
- **Storeys**: 7. Floors at 10.6, 13.6, 16.6, then 2.85 m up to 28.0. The deck is 30.95. Floors 1-2 hold UHS/CaPS
  and floors 3-7 are residential.
- **Residential bays** (`FAC_Bay_*`, 3 linked-mesh variants that differ only in AC-unit placement): cream cast-stone
  (`MAT_CastStone`) bays 2.45 m wide that project 0.25 m. Each has a pair of white sash windows per floor (0.70 x
  1.65 m, sill at floor + 0.85, `MAT_WhiteSteel` frames, `MAT_Glass` set in a 0.18 m reveal), cream spandrels and
  a ledge at floor 3, and runs up to 0.4 m below the coping. Pitch 3.8 m. Count by face:
  - S (Forbes) bar: 7 bays east of the leg and 1 west of it.
  - N courtyard: 11 bays (count unverified).
  - W end: 1 central bay.
  - Leg W and leg E faces: 3 bays each.
  The bays close the 0.3-0.6 m `M_BarMid` steps because their boxes reach 0.7 m behind the face.
- **Floor 2**: a projecting 3-light cream box window (`FAC_BoxWin_*`) under every second Forbes bay and under the
  middle bay of each leg face. Two shallow box windows on the W end. Brick-punched window pairs with cast-stone sills
  everywhere else.
- **Ground floor**: a `MAT_Concrete` base course from grade to 13.9, 0.10 m proud of the brick. It has 2.4-2.8 m
  aluminium windows (sill 11.25, head 13.45) under the bays. Doors:
  - Forbes leg bay: the glazed UHS door, under a vertical strip of grey `MAT_MetalPanel` panels with one window per
    floor (floors 2-7) at the bay's W edge.
  - W end (Morewood Ave): a brown door (`MAT_DarkBronze`) between two window groups.
  - N courtyard: a glazed double residential entrance with a concrete canopy under bay 7 (position unverified).
  - Door sills sit at the DEM grade.
- **E end**: one central column of single windows, floors 2-7, and two ground-floor windows.
- **Roofs**:
  - Brick parapet 0.30 m thick, top 31.90 (lidar 31.85-31.93), with a 0.12 m concrete coping that overhangs 0.04 m.
  - On the leg's W and E sides the parapet is inset 0.8 m, over a concrete cornice band at 30.5-30.97 at the wall line.
  - Leg bay: a concrete roof cap and no parapet.
  - Penthouse: a 0.25 m rim with coping at 36.02, and a roof-access door on its S face.
- **Materials** (shared vocabulary): `MAT_BrickRed`, `MAT_CastStone`, `MAT_Concrete`, `MAT_Glass` (dark, the only
  glass), `MAT_WhiteSteel`, `MAT_DarkBronze`, `MAT_MetalPanel`, `MAT_RoofMembrane`. Box UVs at 1 unit = 1 m.

**Checks (2026-12-01 19:3x)**:
- `hero.mjs stats`: ok. 13,340 tris (massing 112, facades/roofs/detail 13,228), 68 objects, 8 materials, glass
  naming ok. Shadow proxy 112 tris, collider 634 tris.
- `hero.mjs verify`: no regression. `iou_lidar_tolerant` 0.749 (was 0.736), `iou_lidar` 0.650, `iou_osm` 0.862,
  roof median 0.02 m / p95 0.15 m, model-only cells 0, lidar-only 333. It still needs the `--accept-iou` waiver above.
- Renders: `render_view.py` EEVEE from the four pano spots plus an aerial oblique (scratch only, not kept). The
  bay rhythm, the leg-bay strip and door, the base course and the parapet line all read as described.
  - The Forbes panos lie outside the ref.json DEM patch, which ends at y -34. Eye heights there were ground + 1.6
    from the nearest DEM cell. Grade at (195, -45) is about 12.2, so that view sits ~1.6 m low.

**Left for the fix/export pass:**
- REVIEW #5-#7 massing fixes (overrun, leg walls, mid-bar step). Re-run `facades.py` after them.
- REVIEW #8: the breezeway to Morewood Gardens. Gardens' podium stops at v 89.2 and leaves it to this hero. Not
  modelled, because its form is unverified.
- No `SIGN_` panel. No lettering was recorded from the panos, and the UHS sign on Forbes is unverified.
- The N courtyard bay count (11) and the entrance position need confirming.

Morewood Gardens' NOTES date the E-Tower to 1961 (source not given there).

## Fixes after review (pass 4)

Details and checks are in REVIEW.md "Fixes after review". Massing changes in `src/massing.py`, then `src/facades.py`
re-run:
- Leg walls are now at u 147.35 / 160.65. A concrete cornice (30.50-31.00) reaches out to 147.0 / 160.95, and the
  leg parapet inset is 0.40 m.
- `M_BarMid` is v 74.05-87.45. `M_ElevOverrun` is u 154.7-158.4, top 36.45. `M_VentLeg` is v 70.8-71.95.
- **Breezeway decision: this hero owns it.** `M_Breezeway` spans u 152.3-156.0, v 87.25-89.6, with a sloped roof
  from 19.30 to 18.20. It is lidar-derived, and the lidar evidence is in REVIEW.md. It overlaps Morewood Gardens'
  `M_Podium_South`, so nothing is needed in the Gardens lane. The return-free strips either side of it are open
  ground: ref.json keeps only points more than 1.5 m above bare earth. The ground-level storefront glazing on its
  W/E faces is unverified.
- Not done: no `SIGN_` (no lettering recorded), the grade-level objects (REVIEW #11), and the N bay count and
  entrance position. All three are still unverified because no imagery survey ran in this pass.
- Manifest: `data/heroes/morewood_etower.json` has 3 viewpoints (Forbes UHS, Forbes SE, Morewood Ave W end) and
  hideProcedural []. The nearest other OSM building, way/1001793197 (at v 46-48 by Forbes), is a separate structure.
