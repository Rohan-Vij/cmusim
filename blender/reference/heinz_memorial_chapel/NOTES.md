# Heinz Memorial Chapel (`heinz_memorial_chapel`, OSM way/30678681): massing notes for the facade pass

University of Pittsburgh, at Fifth Ave and S Bellefield Ave, on the east edge of the Cathedral of Learning lawn.
**It is not a CMU building**: set `"cmu": false` in the manifest. No other OSM way is part of the chapel. The nearby
neighbours (Mellon Institute, Bellefield Hall, the Pittsburgh Public Schools building) are separate buildings, so
`hideProcedural` stays empty.

- Built 1933-38 and dedicated in 1938. Architect **Charles Z. Klauder** of Philadelphia, who also designed the Cathedral
  of Learning and the Stephen Foster Memorial. French Gothic Revival on a modified cruciform plan.
- Walls are **Indiana limestone**, inside and out. Roofs are dark grey slate. The flèche is **lead-coated copper** over a
  steel frame. It has dulled to a grey-green, so it reads darker than the stone.
- There are 23 Connick stained-glass windows. The two **transept windows are 73 ft (22.3 m) tall**, with a rosette above
  each. From outside the glass reads **dark**, nearly black, with lead and stone tracery.
- The published heights match the lidar. The nave is "100 ft high" (30.5 m), and the ridge is 37.5 - 7.3 = 30.2 m above
  grade. The building is 146 ft (44.5 m) long; the lidar gives u -395.5..-351.3, which is 44.2 m. The transept is 55 ft
  (16.8 m) wide; the lidar gives v 382.6..399.4, which is 16.8 m.
- **Scaffold.** The 2024 lidar and the Google 3D mesh both caught the flèche inside its 2023-25 restoration scaffold.
  The scaffold was a closed box 5.2 x 9.6 m (u -375.5..-370.3, v 386.9..396.5) that ran from the crossing roof to 81.0.
  It had a work deck at 46-48 over the crossing roof and an access tower on the north transept face
  (u -378.5..-369.5, v 399.4..401.8, decks at 48 and 50). None of these are in the model, and the facade pass must
  not model them. The lidar therefore cannot measure the flèche. Its height comes from Pitt: the tip is **256 ft above
  the ground**, which puts it at 7.3 + 78.0 = **85.3**. The spire alone is 124 ft (37.8 m), so its base is about 47.5,
  which is the crossing ridge (46.9). Both figures agree with the lidar. The scaffold top at 81.0 is below the tip;
  the cross and finial would stand above the last deck.
- Google imagery is reference only. Nothing was saved or traced.

Sources for the manifest `sources`:

- https://www.heinzchapel.pitt.edu/visit-2/architecture (Klauder; Indiana limestone; 23 Connick windows; 73-ft transept
  windows; chancel 5 windows, aisles 5, clerestory 4, west gallery 3)
- https://pitt.edu/pittwire/features-articles/heinz-memorial-chapel-facts (the flèche tip is 256 ft above the ground)
- https://en.wikipedia.org/wiki/Heinz_Memorial_Chapel (146 ft long, 55 ft wide at the transept, nave 100 ft high, 1938)
- https://pittnews.com/article/194385/top-stories/restoration-of-heinz-chapel-spire-enters-final-stretch (the
  2023-25 restoration: lead-coated copper on steel, slate)
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1)

## Helpers in `src/`

Run the numpy helpers from the slug folder (`cd blender/reference/heinz_memorial_chapel`) with `python src/<x>.py`.
`_uvz.npy` holds the raw points already in (u, v, z). `src/probe.py` writes it.

- `grid.py u0 u1 v0 v1 step`: max-z grid of the raw points in the plan frame. `sec.py u|v c0 c1 lo hi step`: a section
  showing max / median / count per bin. `uvimg.py lo hi out.png`: a colour height image of the points
  (`renders/analysis/`).
- `point_check.py` (Blender, no save): the massing top against the raw points, as 0.5 m max cells and also per point.
  The scaffold is excluded.
- `iou_cells.py` (Blender, no save): re-runs the verify coverage test and lists every lidar-only cell with its height
  above ground and point spread.
- `massing.py` (Blender): rebuilds `HEINZ_MEMORIAL_CHAPEL_MASSING`. It can be re-run and saves the .blend.

## Frame

TH = 43.26 deg CCW from east, along the OSM long walls. **u runs NE along the nave**, from the west front (u -395.5)
to the chancel apse (u -351.3). **v runs NW.** The south transept faces SE (v 382.6) toward the parterre garden and
fountain. The north transept faces NW (v 399.4). Conversions: `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`,
`u = x cos TH + y sin TH`, `v = -x sin TH + y cos TH`. Z is NAVD88 - 272 m. Every object sits at the identity transform,
with its vertices in world coordinates. The crossing (flèche axis) is at u -373.5, v 390.9, which is x -539.6, y 29.3.

Grade is nearly flat: 7.2-7.3 all round, 7.7 in front of the west portal, and 6.95 at the NE corner. The ground
floor is at grade, a few steps up at the portal.

The walls are at u -394.0 for the west front, u -352.8 for the chancel, and v 385.2 / 396.9 for the clerestory. The
aisles run out to v 382.65 / 399.25. The OSM outline is within about 1 m of the lidar, except that it leaves out the
1.4 m west porch.

## Massing objects (collection `HEINZ_MEMORIAL_CHAPEL_MASSING`, 69 objects, 790 tris)

| object | what | numbers (u, v, z) |
|---|---|---|
| `M_Nave` | clerestory walls. An elongated octagon: 3-sided west end and 3-sided chancel apse, chamfers ~31 deg | ring (-389.5,385.2) (-357.4,385.2) (-352.8,388.05) (-352.8,394.25) (-357.3,396.9) (-389.4,396.9) (-394.0,394.15) (-394.0,387.85). Parapet / wall top **30.0** |
| `M_NaveRoof` | slate roof, one convex solid | sides at slope 1.725 (59.9 deg), eaves at v 386.68 / 395.39, about 1.5 m inside the parapet (a gutter walk). **Ridge 37.52 at v 391.02**. Hipped at both ends: west slope 1.895, eave u -392.26; east slope 1.94, eave u -354.53. The ridge runs u -388.3..-358.4 |
| `M_Transept` | crossing and transept walls | u -380.0..-367.6 x v 382.6..399.4, flat parapet walk at **37.7** |
| `M_TransRoof` | transept slate gable along v | eaves 37.7 at u -377.9 / -369.1, **ridge 46.9 at u -373.5**. The SE and NW gable ends are the 73-ft windows. The lidar gable coping on the SE end peaks at 46.6 |
| `M_TransLat_{W,E}{S,N}` (+ `_Screen`) | low blocks beside the transept, in the aisle bands | u -383.9..-380.0 and -367.6..-362.8. Ledge 28.4, outer screen wall 30.0 (0.85 m S, 1.2 m N). The WS block is open between screen and ledge (v 383.45..384.3), where the lidar sees the aisle roof (16) |
| `M_Aisles` | one-storey aisles plus the chancel ambulatory, as one convex lean-to | outline (-394.1,382.65) (-357.2,382.65) (-351.3,386.3) (-351.3,395.6) (-358.0,399.25) (-394.1,399.25). Top 14.15 at the outer edge, rising at 1.25 to a 16.55 flat |
| `M_Butt_{W,E}{S,N}` | big buttresses through the aisles | u -388.55 and -358.3, 1.0 m wide; weathered top 18.5 at the aisle edge rising to 26.2 at v ±1.65, flat to the wall |
| `M_Butt_ApseS/N` | diagonal buttresses at the chancel-apse corners | at (-352.8,388.05) / (-352.8,394.25), 0.9 m wide, 1.4 m out, top 27.2 falling to 21.0 |
| `M_Pin_00..21` (+ `_Cap`) | square pinnacles, set at 45 deg | 16 at **34.1-34.3**: 4 on the nave buttresses (u -388.5 / -358.3, at the clerestory wall), 2 at the west-front corners (-393.4, 388.1 / 393.8), 2 at the apse corners (-353.4, 388.3 / 393.9), and 8 on the transept-side blocks (u -383.45 / -363.3; v 383.2, 385.4, 396.6, 398.7). 4 at **42.0** at the transept gable corners (u -378.35 / -368.35; v 383.4 / 398.7). 2 at **26.0 / 26.3** on the west porch (-395.0, 387.6 / 394.2). Cap = the top 2.2 m |
| `M_Portal_S/N/Top`, `M_PortalGable` | west entrance porch (main doors and tympanum). Facade pass: the porch is now open, two piers plus the block over a pointed opening \|v - 390.95\| < 3.5 up to 16.9 | u -395.5..-394.0 x v 386.4..395.5, top 18.5. Steep gable v 389.2..392.6 to an **apex of 23.2** on the axis v 390.9 |
| `M_Sacristy`, `M_SacristyRoof` | low annex north of the chancel crossing | u -370.0..-362.4 x v 399.3..406.4. Flat link at 14.4 (v < 401.9), then a low hip (eave 14.85) peaking at 17.0 near v 404.7 |
| `M_FlecheBase`, `M_FlecheStage2`, `M_Fleche` | the flèche (profile set in the facade pass from the 2015 west-front photo) | octagon on the crossing axis. Stage r 2.3 from 42.2 (meets the transept slopes) to 54.5, stage r 1.6 to 58.5, needle r 1.15 to 84.5; finial and cross (facades) to the **tip at 85.3** |

Materials: `MAT_Limestone` (walls, pinnacles, porch), `MAT_Slate` (roof faces), `MAT_LeadCopper` (flèche).

## For the facade pass

- **West front (u -394.0, facing SW toward the lawn).** The porch is a deep pointed portal with the carved tympanum
  and the main doors. Above it is the west gallery: "three windows at the west end". The 3-sided west end has its
  chamfer faces at v 385.2..387.85 and 394.15..396.9. The corner pinnacles reach 34.2.
- **Clerestory (v 385.2 and 396.9, z 16.5..30).** Pitt lists 4 clerestory windows and 5 aisle windows a side. Bays
  run between the buttresses at u -388.55 and -383.45 on the west and -363.3 and -358.3 on the east, plus the chamfer
  faces. Check the bay count against Street View before drawing.
- **Aisles (z 7.3..16.5).** The aisle walls are at v 382.65 / 399.25. They hold 5 windows a side, and the low lean-to
  parapet edge is at about 15.
- **Transepts (v 382.6 SE, v 399.4 NW).** Each gable end is filled by the 73-ft window plus a rosette. The window
  spans roughly z 13..35 and is about 6-7 m wide between the corner pinnacles at u -378.35 / -368.35. The gable
  coping rises to the apex at about 46.6-46.9. Use dark glass (`MAT_StainedGlass` or similar, with `Glass` in the
  name) and limestone tracery.
- **Chancel apse (u -352.8, 3 faces).** It carries the chancel's "five windows". The low ambulatory or sacristy band
  around it is at about 16.
- **Flèche.** Only the outline is known. It is a slender lead-coated copper octagon on the crossing, and the 2023-25
  restoration kept the grotesques. The facade pass should give it a lower open lantern stage with gablets and corner
  pinnacles, then the needle with a finial to 85.3. Keep it inside the scaffold envelope: |u + 373| < 2.6 and
  |v - 391.7| < 4.8. Check the proportions against published photos taken before 2023 or after 2025.
- Roofs: dark slate, `MAT_Slate`. There are copper ridge flashings, a parapet walk at the nave eaves (30.0), and
  another at the transept sides (37.7).

## Lidar fit (2026-12-11)

`node scripts/hero.mjs verify heinz_memorial_chapel`:

- The roof residual compares only **1 cell** (the flat sacristy link: median |r| 0.19, ok). Verify compares only
  flat DSM cells, and every other roof here is a 60-65 deg slate slope, so the verify roof numbers say almost
  nothing about this building. `src/point_check.py` takes their place. Per raw point, within 1.5 m of the surface:
  - nave roof: median +0.045, median |r| **0.109**, p95 0.90
  - transept roof: median +0.059, median |r| 0.24, p95 1.01
  - sacristy: median +0.03, median |r| 0.17
  - aisles: median -0.01, median |r| 0.34. These points include the buttress and pinnacle edges.
  - Over 0.5 m max-z cells in total: median -0.03, median |r| 0.28, p95 1.1.
- `iou_lidar_tolerant` **0.838**, `cells_model_only_beyond_1m` **0**, and `iou_osm` 0.94. Every one of the 169
  lidar-only cells is something other than the chapel (`src/iou_cells.py`):
  - 71: the tree crown north of the sacristy (v > 405.5, height above ground 9-18, point spread up to 13 m).
  - 55: the tree right behind the chancel apse (u > -351, heights 4-9.6, rounded crown, spread up to 6 m).
  - 28: the 3-4 m planting / hedge NW of the west end (u < -384, v 399.7..404.3).
  - 15: the scaffold access tower on the north transept.
  Without them the tolerant IoU would be 1.0. **The export pass needs `--accept-iou "trees N of the sacristy and E
  of the chancel, a hedge NW of the west end, and the 2023-25 spire-restoration scaffold (access tower) are lidar-only;
  0 model-only cells"`.**
- Triangles: 790 (shadow proxy 790 / 3000).

## Uncertainties

- The flèche profile: the scaffold hides it. Only the tip height and the base (the crossing ridge) are anchored.
- The transept ridge, 46.9, sits under the scaffold work deck. It comes from the slopes either side (2.0-2.3) and
  the 46.6 gable coping.
- The SW transept-side block (WS) shows an open slot between its screen wall and ledge. It may be a skylight, a
  stair, or tracery seen from above.
- The aisle / ambulatory lean-to is one convex solid at a uniform height. Around the apse it may really be several
  small chapels.

## Facades (pass 2, 2026-12-11)

`src/facades.py` (Blender, saves) re-runs `massing.py` in-process, then rebuilds `HEINZ_MEMORIAL_CHAPEL_FACADE_{W,S,N,E}`,
`_ROOFS`, `_WINDOW_DETAIL`, `_TRIM_DETAIL` and `_FLECHE_DETAIL` (the three `*_DETAIL` collections carry `cm_collide = 0`), plus
`SIGN_1`. It is re-runnable. `src/views.py` prints the check cameras. **35,786 triangles**, 7 materials, shadow 842 / 3000,
collider 15,708 / 16,000 (tight: anything added to the facades should go into a `*_DETAIL` collection).

**Massing changes made here.** The porch is open (`M_Portal_S/N/Top` replace `M_Portal`). The flèche is three stages,
and its base dropped from 44.0 to 42.2, because at 44.0 the u faces floated 1.5 m above the 2.1-slope transept roof.
The aisle / ambulatory lean-to now uses `MAT_Slate` on its slopes (the west-front photo shows dark roofs on the low
wings). The pre-facade massing is in `src/massing_prefacades.py.bak`.

**Method.** The massing walls are the wall planes. Each wall is a local frame (s along the wall, w outward). Windows put
dark `MAT_StainedGlass` on the wall plane, then one or two stepped limestone orders (0.28-0.5 m wide, 0.3-0.5 m proud),
so every opening reads as a deep reveal. Each window also gets a weathered sill, mullions, Y-tracery sub-arches with an
oculus, and transoms. Everything is box-UV'd (1 unit = 1 m).

**Imagery** (reference only, nothing saved or traced):
- Commons "Heinz Memorial Chapel, exterior.jpg" (Dec 2015, before the scaffold): head-on west front, scaled 0.085 m/px
  between the lawn (7.7) and the porch-gable apex (23.2, lidar). It puts the parapet at 30 and the ridge at 37.5, both
  matching the lidar, and the camera about 35 m out. With that, the flèche tip lands at 85.3, so the photo, Pitt's
  256 ft and the stage heights agree.
- Commons "Heinz Chapel, Oakland, Pittsburgh, 2026-08-03-1.jpg": head-on south transept, 0.094 m/px between grade 7.3
  and the 42.0 transept pinnacles.
- Commons door close-ups: red doors, black iron straps, the dedication plaque.
- Google 3D: the north transept and the apse (both still scaffolded in the mesh).
- Street View from the Cathedral lawn and Fifth Ave (trees hide the base).

### Per elevation
- **West front (u -394.0 / porch u -395.5, faces SW onto the Cathedral of Learning lawn).**
  - The porch: three stepped archivolt orders (opening half-widths 3.5 / 3.05 / 2.6, apexes 16.7 / 16.2 / 15.75,
    springing 12.4). Each order has colonnettes with bases and capitals, and a roll moulding.
  - The tympanum has five canopied figure niches (the centre one taller), over a lintel at 11.6-12.0. A trumeau carries
    a figure on a corbel.
  - Two pairs of red doors (`MAT_DoorRed`, 2.3 m per pair, 7.85-11.6) with iron strap hinges and ring pulls.
  - Two iron wall lanterns on the porch piers, coping and a finial on the porch gable (to 24.8), and a string course
    at 18.4-18.9 across the west end.
  - Two buttresses flank the west window, from the porch top (18.5) to 30, with set-offs. The west window is 2 lights,
    2.8 m wide, 19.6-28.0, under a gabled hood to 29.75. The west gallery chamfers have 2-light windows.
  - The low aisle ends (u -394.1) have single lancets.
- **South and north sides (nave v 385.2 / 396.9, aisles v 382.65 / 399.25).**
  - Clerestory: 2-light windows (2.6 m, 17.6-27.5) in the bays u -385.98 and -360.8 each side. Chancel chamfers and the
    3-light chancel east window (3.5 m) are at the same level.
  - The TransLat blocks have deep two-order arches (17.2-26.6) above and aisle-level windows below. The NE one is left
    out, because it is behind the sacristy.
  - Aisles: 2-light windows (2.0 m, 9.0-13.4) at u -391.6, -386.0 and -360.6, plus the TransLat ones, so 5 a side.
    The ambulatory has one window per face.
  - Nave cornice at 27.75-28.3. The parapet has posts and roundels (blind, standing in for the pierced quatrefoil
    parapet) and a coping at 29.85-30.12. Aisle eaves cornice at 13.75-14.15, broken at the transepts and the porch.
- **Transept ends (S v 382.6 faces the parterre / fountain; N v 399.4 faces Fifth Ave).** These are the
  "73-ft windows". A two-order containing arch (8.6 to an apex of 36.3, 8.6 m wide) frames two separate 2.8 m lancets
  (8.6-31.0, each with 2 lights, Y-tracery and 4 transoms). The lancets stand either side of a ~2 m pier with a statue
  under a canopy. There is a glazed rosette (r 1.6, centre 33.2) with a ring of tracery. On the gable: coping on both
  rakes, an inner blind gable with a roundel, an apex finial (to 49.4), and a cornice at the 37.7 walk.
- **East (chancel apse, ambulatory, sacristy).** The chancel windows are as above. The sacristy has small lancets on
  its W and E faces, and two on its N face beside the accessible door.
- **Water table** all round (grade -0.35 to grade +0.86, 0.16 m proud, weathered top). It follows the lidar grade in
  4 m pieces, so no wall floats.
- **Roofs.** Copper (`MAT_LeadCopper`) ridge rolls on the nave (37.4-37.7) and transept (46.8-47.1) ridges.
- **Flèche (`_FLECHE_DETAIL`, lead-coated copper).**
  - Stage 1 (42.2-54.5): eight louvred lancet openings (47.4-52.6) with mouldings and eight gablets to 55.9. Eight
    corner pinnacles reach 57.4, and eight gargoyles project at 52.4.
  - Stage 2 (54.5-58.5): open panels, pinnacles to 60.6, and gargoyles.
  - The needle has crockets on its eight arrises every 2.4 m and three collars (63.4 / 69.2 / 75.0). A knop sits at
    84.5, with the cross to 85.3.
  - None of it is inside the scaffold-only zones: the work deck and the access tower are still not modelled.

### Entrances
| entrance | where | sill | what is modelled |
|---|---|---|---|
| Main west portal (public) | porch on the nave axis, doors at u -394.1, v 388.35..393.55, world (-554.9, 14.6); faces SW onto the Cathedral of Learning lawn walk | **7.85** (lidar apron 7.72-7.82 across the central 6 m, 7.18 at the foot) | 1.4 m deep porch landing at 7.85, a **1.9 m level apron**, then **4 treads of 0.52 m / 5 risers of 0.137 m** down to the walk at 7.16, the foot at w 3.98 (u -399.48, world (-558.8, 10.9)). Fitted to the lidar after the review (`src/fix/stair_fit.py`): every tread top is 0.05-0.10 m above the highest ground under it, so nothing is buried or flush. Width 9.1 m (the full porch); the outer metre in front of the N pier sits on a 7.9-8.0 lidar hump (planting) and stays partly sunk. Doors closed at the back of the porch, which is walkable up to them |
| North (accessible) entrance | sacristy annex N face, v 406.4, door centre u -366.2, world (-545.2, 45.0); faces NW toward Fifth Ave | **7.36** (lidar max 7.29 under the landing, 7.24 at its edge) | pointed-arch surround, oak double door with vision lites, glazed tympanum, a landing 2.8 x 1.8 m falling 2 % outward from 7.36 to 7.32 (outer riser 0.06-0.09). The water table is broken at the door surround (s 2.45..5.15), so the doors meet the landing, and an automatic-door push-plate post (`cm_collide = 0`). Pitt says the accessible entrance is on the north side, off a level walk from Fifth Ave, with an automatic door. **Which face it is on is an inference**: the sacristy N face is the only north face at grade with no window above it. Check it on site or in Street View once the trees are bare |

No other public doors were found. The south transept base and the ambulatory are hidden by trees in every view. There
was no loading dock.

### Landscape hand-off
- West: the paved walk from the lawn paths to the porch steps, from the stair foot at world (-558.8, 10.9), grade 7.16, out to the Cathedral lawn
  walks, about 3 m wide on the axis. Also the low clipped hedge across the front about 8-12 m out (visible in the 2015
  photo), and the 3-4 m planting NW of the west end (u < -384, v 399.7..404.3; see the IoU cells).
- North: the level accessible walk from Fifth Ave to the sacristy landing edge at world (-546.4, 46.3), landing 7.32, grade 7.24.
- South: the sunken parterre garden and fountain south of the south transept (the formal beds in Google 3D).
- Trees: the two big crowns N of the sacristy and E of the chancel are real trees (`src/iou_cells.py`).

### Lidar check (after the facades)
`hero.mjs verify`:
- `iou_lidar_tolerant` 0.847, up from 0.838 (the gate is still waived for trees and scaffold, as in the massing
  notes).
- `cells_model_only_beyond_1m` 0.
- `roof_residual_median_abs` 0.191 over the single comparable flat cell (unchanged).
- `iou_osm` 0.898: the porch, steps and water table stand outside the OSM outline, which leaves out the porch.
- `model_max_z` 85.3.

### Sign
`SIGN_1` is on the north porch pier, beside the doors, at eye level: text "THE HEINZ\nMEMORIAL CHAPEL" (two lines, so
the letters are legible on the 0.75 m plaque), the heading of the dedication plaque. At integrate, give it a bronze-plaque
style in `data/signs.json` (light raised letters on dark). The plaque's smaller lines are not legible in any source, so they are left off.

### Uncertainties (facades)
- **North entrance location**: see Entrances.
- The **porch steps**: the lidar ground rises 0.6 m over the last 5 m to the threshold. The 2015 photo shows a hedge in
  front, which hides any steps, so a short flight of 5 risers was assumed rather than a ramped walk. The export pass
  refitted it to the lidar (apron to w 1.9, 4 treads 0.52 m, foot at u -399.48); the review read the lidar as steps over
  u -399.4..-396.6, which matches the foot, and the apron is a little deeper than that reading.
- **Tympanum and portal carving** are simplified to niches and figure blocks. The pierced quatrefoil parapet is blind
  (posts and roundels).
- **Window tracery** is generic 2- and 3-light Y-tracery with an oculus. Bay positions follow the massing buttresses
  and the S-transept photo. **Window count is open**: the model has about 32 glazed openings outside the sacristy (4
  clerestory, 4 chamfer, chancel E, west window, 4 TransLat upper, 3 TransLat lower, 6 aisle, 2 aisle-end lancets, 3
  ambulatory, 4 transept lancets) against Pitt's 23 Connick windows. The TransLat upper arches may be blind or counted
  differently by Pitt. Left as built at export: no pre-2023 photo of the long sides was found to settle it. If one shows
  them blind, replace their glass with limestone and keep the orders.
- **The flèche** stage heights come from one head-on photo. The tip is from Pitt.
