# Mudge House: massing hand-off notes (pass 1)

Massing collection: `MUDGE_HOUSE > MUDGE_HOUSE_MASSING` in `blender/mudge_house.blend` (28 objects, 420 tris).
Frame: X = east, Y = north, Z = NAVD88 − 272.0 m, 1 unit = 1 m. Built in place at 1:1. Every full-height
volume runs from 1 m below the lowest bare-earth DEM cell under it (+1.5 m buffer) up to its lidar roof.

The complex is **three OSM ways modelled as one hero**: A `way/27591703` (the 1920s Mudge mansion, "A-tower", on
Morewood Ave), B `way/27591706` (north suite tower, along Fifth Ave) and C `way/27591702` (south suite tower).
**hideProcedural must list all three**: `way/27591703`, `way/27591706`, `way/27591702`.

Re-run in this order:

```
cd pipeline && uv run python ../blender/reference/mudge_house/src/export_ref.py --pad 25    # merged ref.json (A+B+C)
blender -b blender/mudge_house.blend --python blender/reference/mudge_house/src/massing.py   # builds + verifies + saves
blender -b blender/mudge_house.blend --python blender/reference/mudge_house/src/iou_dump.py  # disagreement cells -> hero/iou_cells.json
cd pipeline && uv run python ../blender/reference/mudge_house/src/iou_cells.py              # labels the lidar-only cells
```

`ref.json` comes from `src/export_ref.py` (the stock exporter takes one OSM id; it is patched to union A+B+C, as
gates_hillman does). The footprint has 3 rings (1,757 m²), B and C are dropped from `neighbors`. Probes:
`src/lidar_probe.py` (raster/edges/grid/hist, env `TH` = grid rotation), `src/cellmap.py` (median z per cell in a
z window), `src/roofunits.py` (clusters on a flat roof), `src/zgrid.py` (DEM/DSM table).

## 1. Lidar check (`node scripts/hero.mjs verify mudge_house`)

| metric | value | target |
|---|---|---|
| roof_residual_median_abs | **0.03 m** | ≤ 0.15 |
| roof_residual_p95_abs | **0.12 m** | ≤ 1.0 |
| cells_model_only_beyond_1m | **0** | 0 |
| iou_osm | 0.816 | n/a |
| iou_lidar_tolerant | **0.761** | ≥ 0.97 (gate 0.95): **not met, trees** |

Of the 703 lidar-only cells (`src/iou_cells.py`): 459 `tree` (returns penetrate), 70 `canopy_high` (dense crowns
above every roof edge they touch: the courtyard tree reaches z 32-34, 22 m over grade, and covers ~25 × 30 m within
6 m of all three wings; the tree row along C's south wall is at z 24-26 over a 21.3 roof), 76 `low_edge` (DSM smear /
no raw returns). Without those: **0.958**. The other 98 `solid` cells are almost all dense canopy below the roof lines,
checked group by group in `cellmap.py`:
- the hedge / tree row between B and Fifth Ave (world x 189-214, y 247-251, 3.3-4.6 m over grade);
- the lower crown of the courtyard tree (x 207-224, y 194-229, 15-20 m);
- the tree row south of C (x 209-228, y 175-176);
- the tree cluster north of A (x 237-251, y 229-243, crowns 13-18 m, visible in the top-down imagery);
- the Morewood street trees east of A (x 251-254, y 196-219, 6-8 m east of the wall);
- **open: a flat surface at 13.0-13.8 (3.5-4.8 m over grade) just west of B**, x 182-188, y 227-239
  (grid GB u 184-192, v 227-235). It may be a pergola, terrace canopy or shed against B's W end. Not modelled.
  Facade pass: check Street View from the Devonshire Rd side. If it is a roofed structure, add it.
The export pass will need `--accept-iou` with that reason (precedent: gates_hillman, 0.821).

## 2. Frames

- **G** = grid rotated +2.1° (CCW from east): `u = x cos + y sin`, `v = −x sin + y cos`. A, C, the annex and the link
  are square to it (C's N/S roof edges hold v 184.65 / 171.08 within 0.1 m over 36 m).
- **GB** = grid rotated +1.1° for B (its N/S edges hold v 240.52 / 226.88 within 0.1 m; in G they drift 0.65 m).
  `massing.py` has `G(u, v)` and `GB(u, v)` → world. All numbers below are in those grids unless they say "world".

## 3. Volumes (object names, measured lines, tops)

| object | outline | top | notes |
|---|---|---|---|
| `M_A` | G u 239.65–254.52, v 183.15–224.20 (world SW 232.78,191.81 / SE 247.64,192.35 / NE 246.13,233.38 / NW 231.27,232.83) | cornice 22.30, hip ridge **23.93** | Walls to the cornice outline. A 0.45 m flat cornice band at 22.30 is followed by a hip at pitch 0.233 (13.1°). The ridge runs along u 247.085 from v 190.58 to 216.77. The facade pass should inset the walls ~0.3-0.45 m behind the cornice line. |
| `M_BowSouth`, `M_BowNorth` | segmental bays on A's E wall: chords v 192.9–198.7 (sag 1.4) and v 208.0–213.8 (sag 1.2) | 22.30 | Full height under the cornice (the cornice returns 22.3 run out to u 255.5–256). OSM draws them ~1 m further north. |
| `M_PorchEast` | u 254.3–256.3, v 201.3–205.7 (world ≈ 247.8, 212.7) | 15.15 | Canopy / porch roof between the bows on the Morewood front: the A entrance. |
| `M_ChimneyBreastS/N`, `M_Chimney{S,N}{1,2,3}` | S: v 182.70–184.15, stacks u 243.0–245.0 / 246.3–247.5 / 249.3–250.5. N: v 222.90–224.30, stacks u 243.5–245.0 / 246.3–247.5 / 249.0–250.3 | breasts 23.40, stacks S 26.10 / N 26.55 | Three stacks on each gable-end chimney mass. They project ~0.4 m past the S/N walls. |
| `M_RoofBox{SW,NW,SE,NE}` | u 242.0–244.5 × v 196.3–197.3 / 209.8–210.8; u 247.5–249.0 × v 193.8–196.3 / 210.5–213.2 | 24.85 | Four boxes on the hip, symmetric about the ridge (vents / skylight housings). |
| `M_AnnexSouth` | u 231.90–239.95, v 191.25–197.30 | 19.80 | Flat roof 19.6–19.7 inside a 20.0 parapet. Courtyard side of A, not in OSM. |
| `M_AnnexStrip` | u 236.85–239.95, v 197.25–210.80 | 20.00 | 2.8 m wide strip along A's W wall (stair / corridor). |
| `M_AnnexBlock` | u 232.75–239.95, v 210.75–216.10 (world ≈ 228.0, 221.9) | 22.05 | 22.2–22.3 coping on its S edge. |
| `M_LinkAB` | u 236.60–239.95, v 216.05–227.75 | 13.73 | One-storey link along A's W wall into B's SE notch (600 returns 13.68–13.84). |
| `M_Vestibule` | u 233.8–236.4, v 185.3–188.4 (world ≈ 228.1, 195.3) | 16.10 | Small block in the gap between C and the annex, returns 15.3–16.5 (stair / entry). Uncertain; check in Street View. |
| `M_B` | GB u 192.50–236.95, v 226.88–240.52, SE notch u > 233.0, v < 231.2 (world SW 188.11,230.53 / NE 232.29,245.02 / NW 187.85,244.17) | **19.48** flat | 0.1–0.15 m coping. Ground falls 10.0 (E) → 8.5 (NW). |
| `M_C` | G u 196.55–240.45, v 171.08–184.65, NE notch u > 237.4, v > 180.6 (world SW 190.15,178.17 / SE 234.02,179.78 / NW 189.65,191.73) | **21.30** flat | Ground 9.5 (W) – 11.0 (E). |
| `M_UnitB1–3`, `M_UnitC1–2` | small clusters (see `massing.py`) | 19.9–22.1 | Rooftop units 0.6–1.1 m over the membrane. The imagery shows more small kit on both roofs. |

The gaps are real. Between C's NE notch (v ≤ 180.6 at u > 237.4) and A's S wall (v 183.15) the lidar is bare ground,
and there is 1.2 m of ground between C's N wall and the vestibule. A and C do not touch above ground. A and B
connect only through `M_LinkAB`.

## 4. Levels, floors, grades

- Ground (DEM): under A 10.75–10.95, flat. Under C 9.5 (W) to 11.0 (E). Under B 8.5 (NW) to 10.0 (E). The site
  falls NW toward Fifth Ave / Devonshire Rd. Courtyard 9.6–10.4.
- **A** (mansion, floors 1–3 per CMU Housing): 11.45 m from grade to the cornice, so ~3.8 m per storey. In the 3D
  imagery the top storey has smaller windows (attic storey under the cornice).
- **B** (floors 0–3): 19.48 − ~9.3 = 10.2 m, so 4 storeys of ~2.55 m. Floor 0 is a garden level that is partly
  below grade on the high (E / courtyard) side.
- **C** (floors 0–3): 21.30 − ~10.2 = 11.1 m, so 4 storeys of ~2.75 m.

## 5. Materials and elevations (for the facade pass)

From the Google Maps 3D obliques (Morewood side, heading 270) and the top-down; reference only, nothing saved:
- **A**: pale cream / limestone-coloured ashlar (or smooth stucco), Italian-Renaissance-revival mansion with a strong
  cornice at 22.3, a low hipped roof in pale tan (`MAT_RoofTile` placeholder: tile vs painted metal not
  resolved), and white chimney stacks at the N and S ends. **E front (Morewood Ave)**: symmetric, two full-height
  bowed bays, and the porch / entrance canopy between them. Regular punched windows, about 7–9 bays across the flat
  parts. W (courtyard) side: the annex, strip and link volumes, which look like the same pale masonry.
- **B and C**: 1960s flat-roofed suite towers with white membrane roofs. Wall material **not confirmed**:
  `MAT_BuffBrick` is a placeholder. The oblique suggests a light (buff / grey) facade, with brick tones possible.
  Check in Street View from Fifth Ave (B N face), Morewood Pl / Morewood Ave (C S and E faces) and Devonshire Rd
  (W ends).
- Courtyard: lawn, paths, the koi pond near the courtyard's W (open) end (visible in the top-down imagery) and the very
  large central tree. All of that is landscape, not hero.
- Entrances: the A porch on Morewood Ave; CMU move-in maps put entries on Morewood Ave and Morewood Pl (south). The
  vestibule between C and the annex is probably one. Not verified at street level.

## 6. Sources

- USGS 3DEP 2024 lidar (`ref.json`: raw returns + 1 m DSM/DEM); OSM ways 27591703, 27591706, 27591702.
- CMU Housing, Mudge House: https://www.cmu.edu/housing/our-communities/residences/mudge.html (A-tower = the
  original mansion, B/C suite towers, floors A 1–3 / B 0–3 / C 0–3, courtyard with koi pond, 310 residents).
- CMU "Home away from home" (2008): https://www.cmu.edu/homepage/beyond/2008/spring/home-away-from-home.shtml
  (Fifth Avenue mansion of Edmund W. and Pauline Mudge, given to CMU in 1958).
- Google Maps 3D (reference only, never saved or traced).

## 7. Uncertainties / to check in the facade pass

1. Architect and construction year of the mansion: not found in published CMU sources (only the 1958 gift).
2. B / C wall material and window module (no street-level survey yet: the Chrome session hung under load).
3. The flat 13.0–13.8 structure west of B (§1) and the `M_Vestibule` block: confirm or drop.
4. The bows' exact plan: lidar (cornice returns) puts them ~1 m south of OSM. Trust the lidar for the cornice line.
5. A's roof covering (tile vs metal) and whether the four roof boxes are skylights or vents.
6. `M_AnnexSouth` reads as a parapeted flat roof 19.6–19.7 with a 20.0 rim: the massing uses 19.80 for the top.

## 8. Facades (pass 2)

Script: `src/facades.py` (re-runnable; re-execs `massing.py` without verify, rebuilds every other child collection of
`MUDGE_HOUSE`, box UVs at 1 unit = 1 m, lidar check, saves):

```
blender -b blender/mudge_house.blend --python blender/reference/mudge_house/src/facades.py
```

Collections: `MUDGE_HOUSE_FACADE_{E,N,S,W}` (skins with recessed openings; they collide), `MUDGE_HOUSE_TRIM_DETAIL`
(sashes, frames, sills, surrounds, hoods, belts, modillions, crown, balustrade, copings; `cm_collide = 0`),
`MUDGE_HOUSE_ROOFS` (hip / ridge caps, chimney caps, roof-box louvres, B / C hatches, vents, unit curbs; `cm_collide = 0`).

**Massing change (lane file, re-verified):** the lidar outline of A is the cornice's outer edge, so `massing.py` now
stands A's ashlar walls `A_IN = 0.35` m behind it up to a cornice soffit at `A_CB = 21.55`, with the cornice block
(21.55-22.30) on the lidar line. The bows are split the same way (`M_BowSouth/North` = bay walls with 5 facets on the
shrunk circle, `M_BowSouthCornice/NorthCornice` = the cornice on the lidar arc). The annex / strip / block / link and
the porch now butt the inset wall. The plan and roof seen by the lidar are unchanged: 30 massing objects, 492 tris.

### Evidence and what is inferred

Street View could **not** be used: the machine was at 100 % CPU and the Google Maps tab froze twice (screenshot
timeouts). That happened in the massing pass too. The lock was released and the tab closed. So the facades rest on the massing pass's
Google 3D oblique (Morewood Ave, looking W) and top-down notes (§5), CMU Housing (floors; B / C semi-suite quads have
"three floor to ceiling windows" per a photo caption), and the lidar. **Every count below is to be checked against
Street View in the review.** Renders: `renders/{e_morewood,n_fifth,s_morewoodpl,w_courtyard}.png` (WORKBENCH,
eye 1.6 m over the local grade).

**A (mansion).** Levels: floor 1 at 11.45 (grade 10.85), windows sill/head 12.15/14.45, 15.85/18.05, attic
19.55/20.85. Belt courses at 15.00-15.25 (it lines up with the porch roof at 15.15) and 19.15-19.30, a water table to
11.55, a bed moulding and modillions (every ~0.6 m) under the soffit, and a crown moulding at the cornice top (0.1 m past
the lidar line). Openings are punched in the ashlar with an architrave surround, a stone sill, a white double-hung sash
(meeting rail and centre muntin), and a cornice hood on floors 1-2.
- E front (Morewood): 3 window bays on each flat end part (v 185.6 / 188.4 / 191.2 and the mirror at 215.6 / 218.4 /
  221.2), 2 bays in the centre part (v 200.0 / 207.0). Bows: windows in the 3 middle facets of 5 on every floor.
  Porch (M_PorchEast): an **enclosed stone porch** with a door pair and a glazed transom on its street face, a window on
  each side face, a cornice, and a stone balustrade on its roof. There is a French door onto it on floor 2, and 4
  steps down to the walk. Whether the porch is open (columns) or enclosed is **unknown** (the massing is a solid block
  to 15.15).
- S / N ends: a full-height chimney breast under the three stacks (u 243.0-250.5 / 243.5-250.3), flush with the
  cornice line, and one window column on each side of it. Below the eave the breast is **inferred** (the lidar only
  sees the stacks).
- W (courtyard): windows on all floors south of the annex (v 185.6 / 188.4), and on floors 2-3 above the link
  (v 218.4 / 221.2). Elsewhere the annex volumes cover it.
- Annex / strip / block / link / vestibule: the same ashlar, plain (hood-less) windows on A's floor lines, a stone
  coping. The link has 3 windows and a courtyard door. The vestibule has a door and a flat metal canopy on its E face
  (toward the walk from Morewood between C and A) and a window on each other face. All of this is **inferred**.
- Roof: `MAT_RoofTile` hip, with ridge and hip caps. The chimney stacks get a stone cap and a dark flue band. The four
  roof boxes get a dark louvre band and a cap (they are read as vents; skylight is still possible).

**B / C (1960s suite towers).** Walls are still `MAT_BuffBrick` (**unconfirmed**). The floors are B 8.75 / 11.35 /
13.95 / 16.55 (2.60 m) and C 9.60 / 12.45 / 15.30 / 18.15 (2.85 m), both up to a parapet with a stone coping at the
lidar roof. The long faces carry one tall window (0.94 × 2.10 m, sill 0.30 over the floor: "floor to ceiling") per
1.55 m module on every floor, with 1.3 m of solid brick at each end. Garden-level windows that would sit below the
local grade are dropped or shortened. The end walls carry one central window column. Doors (glazed pair, transom,
flat metal canopy), all **inferred**: B at its W end (Devonshire side) and on its courtyard face near the W end. C on
its Morewood Ave end (CMU move-in maps put an entry on Morewood), on its Morewood Pl face near the E end, and on its
courtyard face near the W end. The window module, the grouping (rooms of 3 windows?) and any slab or spandrel banding
are the biggest open questions on B / C.

**Signs:** none modelled. No wording was verified (no Street View). If there is a "Mudge House" stone or plaque at the
Morewood entrance, add it as `SIGN_<n>`.

**Still open from §7:** the 13.0-13.8 flat structure W of B (not modelled), the vestibule, B / C material, A's roof
covering, the architect and build year.

### Numbers

| metric | massing | facades |
|---|---|---|
| iou_lidar_tolerant | 0.761 | **0.774** (gate 0.95: trees, see §1) |
| roof_residual_median_abs | 0.03 | 0.03 |
| roof_residual_p95_abs | 0.12 | 0.13 |
| cells_model_only_beyond_1m | 0 | 0 |
| model_max_z / dsm max | 26.55 / 26.57 | 26.55 / 26.57 |
| triangles | 420 | **31,796** (massing 492, facades E/N/S/W 1,054 / 3,550 / 3,622 / 634, trim detail 21,958, roofs 486) |
| materials | 5 | 8 (Stone, RoofTile, BuffBrick, RoofMembrane, MetalPanel, Glass, WhiteSteel, DarkBronze): at the 8-mesh pack limit |
| SHADOW / COLLIDER | 420 / 420 | 492 / 3000, 14,419 / 16000 |

Material budget note: `MAT_CastStone` was deliberately **not** added: trims are `MAT_Stone`, because the pack allows only
8 visual meshes (one per material). Any new material needs one of the 8 to go.

## 9. Review and fixes (pass 3 / 4)

See `REVIEW.md`. Street View finally loaded and settled several open questions. B and C are pale limestone ashlar
like A, so `MAT_BuffBrick` is gone. Their windows alternate wide 3-light and narrow, with garden-level windows and a
string course. C's Morewood end is blank. A's S and N ends have four window columns on every floor, with no blank
breast. Exported and packed: `public/models/mudge_house.glb` (690 kB, 7 primitives, 26,984 tris). Manifest
`data/heroes/mudge_house.json`, `hideProcedural` way/27591706 + way/27591702.
