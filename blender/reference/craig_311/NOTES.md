# 311 S. Craig St. (`craig_311`, OSM way/44156182)

CMU-occupied, leased (map code CA on the CMU master building list and campus maps; CMU lists FIRM / Computing
Services offices and two flexible classrooms, CA 108 and CA 115, at this address). OSM tags `building=university`,
`addr 311 South Craig Street`, 602 m2. It is the plain four-storey cream-painted masonry box **behind** the Craig Center
row (craig_center hero, way/543159680), not on Craig St itself. Its S face is on **Filmore St** (Street View Nov 2024
labels that pano "4612 Filmore St"), its E face on the Zebina Way surface lot, and its N face on the small lot S of
Winthrop St. Google 3D pins "Integrated Innovation Institute" and "Pittsburgh Arts & Lectures" on it. No architect
or year found (it reads as a 1960s-80s painted concrete-block / stucco office block).

Scripts (re-runnable, run from the repo root):
- `src/massing.py`: rebuilds `CRAIG_311_MASSING`, runs the lidar check, saves.
- `src/ana.py`: lidar helpers in grid G (`fp`, `map <cell> <u0> <u1> <v0> <v1> [max|med|min]`, `box ...`);
  `_pts.npy` (u, v, z in G) is regenerated from ref.json.
- `src/edges.py [zmin]`: edge extremes per 2 m slice.
- `src/iou_dump.py` (Blender, never saves) + `src/iou_cells.py` (plain python): verify's lidar-only cells
  classified by raw points.

## Frame

- World W: X east, Y north, Z = NAVD88 - 272 m.
- Grid G = the S Craig St grid shared with craig_center, rotated +5.05 deg CCW: `u = x cos + y sin`,
  `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos`. u runs east, v north. All coordinates below are G.
- Compass: S face (Filmore St) faces bearing 185 (G -v); E face (lot) bearing 95 (G +u); N face bearing 5 (G +v);
  W face bearing 275 (G -u, a party wall against Craig Center's one-storey back strip).
- Ground (DEM): W side 5.6 (Craig Center yard level), Filmore St sidewalk at the S face 5.45 (W end) to 4.9 (E end),
  E side falls from 4.8 (v 60) to 3.6 (v 80 .. 96), N side 5.1 (W) to 3.6 (E). So the E and N faces show up to
  ~2 m more wall than the S face: a lower-ground storey is likely exposed at the NE (unconfirmed).

## Massing (lidar)

| Object | G box | Top (Z) | Notes |
|---|---|---|---|
| `M_Main` | u -241.05 .. -222.05, v 60.85 .. 96.05 | 17.62 (roof deck) | 19.0 x 35.2 m. Roof p50 17.62 (p5 17.51, p95 17.70, n 7743). W edge: roof edge -240.97 .. -241.02 all along (OSM's 0.5 m kink at v 75.56 is not real); E: wall-face -222.0 .. -222.2; S: wall-face p50 60.93 .. 61.34, roof edge 60.73 .. 60.82 (OSM 61.5 is short); N: wall-face p50 95.9 .. 96.07 (OSM 95.1 is 1 m short) |
| `M_ParapetS/N/W/E` | 0.30 m ring on the deck edge | 18.15 | parapet/coping p50 18.15 (18.13 .. 18.20) |
| `M_RoofUnit0` | u -236.6 .. -232.5, v 78.2 .. 80.7 | 19.70 | rooftop air handler (Google 3D: grey box with fan grilles) |
| `M_RoofUnit1` | u -231.2 .. -226.7, v 78.2 .. 80.7 | 19.62 | second air handler; a 19.1-19.3 duct link in the gap is not modelled |
| `M_RoofCurb` | u -240.75 .. -237.6, v 73.5 .. 75.9 | 18.15 | raised block at parapet height against the W parapet (roof hatch / stair bulkhead curb; n 101 at 18.16) |

Height: 12.2 m above Filmore St to the deck, 12.7 m to the coping; 14.0 / 14.5 m above the NE lot.
Z_BASE 2.57 (ground min - 1). Materials (massing): `MAT_PaintedMasonry` (walls, parapet), `MAT_RoofMembrane`
(deck), `MAT_MetalPanel` (units). 96 triangles; the massing is the shadow / collider source.

Shared wall with craig_center: its massing stops at u -241.15 (`M_LowEast` top 9.75, `M_Strip` 9.80 for v 74.6 .. 98.9;
for v 60 .. 74.6 its rear ell stops at u -245.0 and a yard with a tree lies between). This hero's W face starts at
-241.05, so nothing overlaps; craig_center was not touched. Above z 9.8 (and the whole height at v 60.85 .. 74.6) the
W face is exposed and visible over the Craig Center roofs: it needs a facade, not a blank party wall.

## Lidar check (massing pass)

`node scripts/hero.mjs verify craig_311`: roof median 0.04 m, p95 0.10 m, bias -0.02, `cells_model_only_beyond_1m` 0,
iou_osm 0.897, **iou_lidar_tolerant 0.725** (gate 0.95 missed; a waiver is needed, same situation as craig_center).

`src/iou_cells.py` attributes every one of the 296 lidar-only cells (verify's mask takes structure within ~6 m of
the outline, and this building is boxed in by neighbours):

| Class | Cells | Evidence |
|---|---|---|
| Craig Center, way/543159680 | 133 | its OSM outline W of u -241 (the craig_center hero) |
| way/543159691 (red-brick house E of the S end, on Filmore St / Zebina Way) | 36 | its OSM outline |
| way/543159678 / 543159679 (small buildings N) | 29 + 22 | their OSM outlines |
| neighbour edge (outline offset < 3 m) | 7 | |
| tree, rough (p90-p10 > 1 m) | 35 | the yard tree SW (u -243 .. -241, v 62 .. 71), Filmore St and lot trees |
| tree / DSM smear (no raw returns) | 28 | |
| Filmore St utility poles / transformers / wires (18.2-18.4) and parked vehicles | 6 | S of v 60.3 |

Tolerant IoU without neighbour cells 0.919, without neighbour + tree cells **0.992**, without all explained cells
**1.000**. Suggested waiver for the export pass:
`--accept-iou "lidar-only cells are neighbours inside the ~6 m buffer: Craig Center way/543159680 (133), way/543159691 (36), way/543159678/9 (51), outline offsets (7); tree crowns and smear (63); Filmore St utility poles and cars (6) (src/iou_cells.py); neighbour+tree-masked tolerant IoU 0.992; 0 model-only cells, roof median 0.04 m"`

## Facades (evidence for pass 2; reference only, nothing saved)

Street View Nov 2024 on Filmore St (40.44527, -79.94826, headings 330-40), Street View Nov 2020 from the Zebina Way
lot (40.44555, -79.94807, heading 275), Google 3D obliques from 8 headings (Dec 2026 session).

- **Walls**: smooth cream / off-white painted masonry (stucco-like finish) on all four faces, `MAT_PaintedMasonry`
  (0.80, 0.79, 0.76). Grey **split-face block plinth** under the S face (about 0.6-0.9 m above the sidewalk), the
  ground floor sits just above sidewalk level. No cornice: the parapet is a plain wall continuation with a thin coping.
- **Floors**: 4 storeys above Filmore St. Deck 17.62 - sidewalk 5.2 = 12.4 m: plinth/ground floor to ~6.0,
  floor-to-floor about 3.0-3.1 m (approx. floor levels 5.9, 8.95, 12.0, 15.05; check against the window heads).
- **S face (Filmore St, v 60.85, 19 m wide)**: symmetric. Two large industrial-style windows per floor in the middle
  (each about 3.2-3.5 m wide x 1.8 m tall, 4 columns x 3 rows of panes with a thicker horizontal mullion, white /
  light frames), separated by a wide plain pier; at **both corners a recessed open bay** (about 1.5-2.0 m wide, ~1 m
  deep, the full height of each storey opening, a smaller window or a set-back wall at the back; the W corner void
  shows Craig Center's red brick through it), so each corner reads as a stack of square holes framed by the painted
  wall. Keep these as recesses in the facade skin; the massing box stays closed (lidar cannot see into them).
  Overhead power lines and two utility poles on the Filmore St curb (not part of the hero).
- **E face (lot, u -222.05)**: mostly blank painted wall; a vertical column of windows (paired, 4-5 rows) near the N
  end and a few small windows near the S end (Google 3D, soft); lower ground exposed along the lot (ground 3.6-4.8).
  The red-brick house way/543159691 stands 3.5 m E of the S end (not this hero).
- **N face (v 96.05)**: a regular grid of windows (about 4 bays x 4-5 rows) facing the small Winthrop-side lot
  (Google 3D heading 135 / 180, soft). Probably the main entrance side or the E side; not confirmed.
- **W face (u -241.05)**: above Craig Center's 9.8 m back roofs, plain painted wall with a few windows (Google 3D
  heading 90, soft); at v 60.85 .. 74.6 it faces Craig Center's rear yard (tree).
- **Roof**: light membrane with dark staining at the edges, two grey air handlers mid-roof (`M_RoofUnit0/1`), the
  W-side curb block, thin parapet coping all round.
- **Signs**: none legible on the S or E face in Street View; Google pins only (Integrated Innovation Institute,
  Pittsburgh Arts & Lectures). Do not invent lettering.

## Uncertainties

- Entrance location (N face from the Winthrop-side lot, or E face from the Zebina Way lot): not seen in the views used.
- Whether a lower-ground storey is exposed on the N and E faces (ground 3.6 vs 5.2 on Filmore St).
- Depth of the S corner recesses (~1 m assumed) and the exact window counts on the E, N and W faces (Google 3D only).
- `M_RoofCurb` purpose (hatch / bulkhead) unknown; height from lidar.

## Sources

- CMU master building list (2019): 311 S. Craig St., code CA: https://www.cmu.edu/assets/pdfs/cmu-master-building-list-2019.pdf
- CMU classrooms list (CA 108, CA 115): https://www.cmu.edu/es/docs/classrooms.pdf
- CMU building access list (311 S. Craig): https://www.cmu.edu/idplus/services/building-access.html
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024) via ref.json.

## Facades (pass 2)

Script: `src/facades.py` (Blender, re-runnable). It re-execs `massing.py` (no verify / save), rebuilds every other
child collection of `CRAIG_311`, adds box UVs (1 unit = 1 m), prints stats, runs the lidar check and saves. Method as
craig_center: each elevation is a painted skin 0.10 m proud of its massing face with recessed openings (glass 0.02 m
out of the massing face, painted reveals), so the massing stays the shadow / collider source.

**Massing change (this pass):** `M_Main` now has the **corner loggias** cut out (`massing.py` `VOIDS`, one EXACT boolean
per cutter, the cutters are deleted again). Each is a 2.30 x 2.30 m square at the corner minus a 0.30 x 0.30 m corner
pier, one per storey: floor lines **6.90 / 10.35 / 13.80**, void height 2.70 (heads 9.60 / 13.05 / 16.50), the floor
bands between them and the 1.1 m band under the deck stay solid. SW, SE and NE are open on both faces; NW is open to
the N only (its W side is the party side over Craig Center's strip). The roof plan is unchanged: verify is identical
apart from the skin (roof median 0.04, p95 0.10, model-only cells 0). Massing is now 420 triangles (shadow proxy 396).

### Evidence (reference only, nothing saved or traced)

- Street View Nov 2024, pano "4612 Filmore St" (in Filmore St opposite the S face), headings 345 and 10, pitch 12-18:
  - **3 storeys** of windows over the plinth (not 4: the massing pass's estimate). Deck 17.62 - sidewalk 5.2 = 12.4 m is
    a grey split-face block plinth (to ~6.35), a short painted band, then three ~3.45 m storeys and a ~1.1 m parapet band.
  - Two large windows per storey, about 3.5 x 2.35 m, white aluminium: 4 lights wide, a transom light over three rows.
    A wide plain pier between them.
  - At **both corners a stack of three open bays**. Craig Center's brick (W), the brick house (E) and the sky show
    through them, so they are open on both faces, with a slim pier at the very corner. A window / door sits in the back wall.
  - A thin horizontal joint at each floor line, a plain parapet with no cornice, and no door or sign on this face.
- Street View Nov 2020 from the Zebina Way lot (two panos, E and NE of the E face):
  - The E face is mostly blank: a wide window column S of the middle, a narrow column, and a 3-high column of white
    windows about 4-5 m S of the NE corner.
  - The **NE corner bay stack**, with a slim pier on the N.
  - The **lower-ground storey is exposed** (ground 3.6): split-face block, with **two roll-up garage doors** at the N end,
    yellow guard posts and two wall packs. A wood fence runs S of the doors (site, not modelled).

### What is modelled

| Elevation | Modelled |
|---|---|
| S (Filmore St) | block plinth to 6.35; two 3.5 m windows per storey at s 3.6-7.1 / 11.9-15.4 from the W corner (sill floor+0.20, head floor+2.55; 4 x (transom + 3) lights); SW and SE loggia openings (s 0.3-2.3 from each corner); floor-line joints |
| E (Zebina lot) | block lower storey with 2 roll-up doors v 88.1-91.4 / 91.8-95.1 (grade to +2.5), guard posts, wall packs; windows: narrow v 66.0-66.9 (storeys 2-3, soft), 2-light v 80.2-81.8, narrow v 84.2-84.9, 2-light v 88.6-90.4 (storeys 1-3); SE and NE loggia openings |
| N | **assumed** mirror of S (two big windows per storey, NE and NW loggias); Google 3D only, soft |
| W | windows v 68.0-69.6 (storeys 1-3, over Craig Center's rear yard), v 80.0-81.6 and 88.6-90.4 (storeys 2-3, above the 9.8 m strip roof); SW loggia open to W; **no skin below 9.85 for v 74.6-96.05** (Craig Center's massing face is at u -241.15, the skin plane: avoids z-fighting) |
| Loggias | concrete sill reveal, door-height glazed panel (1.1 x 2.33, transom) on each back wall that faces an open side |
| Roof | sheet-metal coping over the 0.30 parapet; both air handlers get fan discs and louvre panels on their long sides plus a base curb; a duct link between them (lidar 19.1-19.3); a hatch on the W curb block; 3 vent stacks |

Collections: `CRAIG_311_FACADE_ALL` (skin, reveals, glazing, doors), `CRAIG_311_WINDOW_DETAIL` (frames, mullions,
slats, posts, wall packs; `cm_collide = 0`), `CRAIG_311_ROOFS`, `CRAIG_311_ROOFS_DETAIL` (`cm_collide = 0`).
New material names: `MAT_WhiteMetal` (frames), `MAT_Joint`, `MAT_GarageDoorGrey`, `MAT_SafetyYellow`,
`MAT_MetalCoping`. Shared ones: `MAT_PaintedMasonry`, `MAT_SplitFaceBlock`, `MAT_Glass`, `MAT_Concrete`,
`MAT_MullionDark`, `MAT_MetalPanel`, `MAT_RoofMembrane`, `MAT_Void`. 13 materials (pack regroups to <= 8 meshes).
No signs: nothing is legible on the S or E faces.

**Totals:** 3048 triangles (massing 420, facade 1230, window detail 962, roofs 128, roof detail 308).
Shadow proxy 396, collider 2043.
Verify after facades: tolerant IoU **0.7321** (massing pass 0.7247; still needs the waiver above), roof median 0.04,
p95 0.10, bias -0.01, model-only beyond 1 m 0, lidar-only beyond 1 m 288 (all neighbours / trees as classified above),
model max z 19.76 = DSM max 19.76.

Renders (EEVEE, `renders/`): `filmore_wide.png`, `filmore.png`, `filmore10.png` (S face from Filmore St), `se_void.png`
(SE loggia), `e_lot.png`, `ne_lot.png` (E face from the lot), `sw_air.png`, `nw_air.png` (obliques). Compared with the
Street View frames above, the S face matches: bay rhythm, window proportions and lights, corner stacks, plinth and
joints. The E face matches the doors, the NE stack and the window column next to it.

### Open questions (facades)

- **Entrance:** not on the S or E faces. Craig Center's directory reads "CRAIG CENTER / 311 South Craig Street", so the
  building is probably entered through Craig Center's one-storey back strip on the W side. No exterior door is modelled.
- **N face:** layout assumed (mirror of S). Also unknown whether the NW loggias are open to the W.
- Loggia depth (2.3 m) and whether the loggia floors sit at the opening sill or ~1 m lower behind a guard band.
- E face window positions are from oblique lot views (about +-0.5 m), and the windows near its S end are soft.
