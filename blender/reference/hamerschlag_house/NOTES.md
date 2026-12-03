# Hamerschlag House: massing notes (for the facade pass)

OSM way/27591466 (`building=dormitory`, addr 5122 Skibo Drive; Google lists 5134 Margaret Morrison St). Collection
`HAMERSCHLAG_HOUSE`, massing in `HAMERSCHLAG_HOUSE_MASSING` (`src/massing.py`, re-runnable:
`"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/hamerschlag_house.blend --python blender/reference/hamerschlag_house/src/massing.py`).
The script rebuilds the collection, runs the lidar check and saves. `ref.json` and `blender/hamerschlag_house.blend`
were created fresh in this pass (`hero.mjs ref` / `blend`). Helpers in `src/` (run from this folder with
`../../../pipeline/.venv/Scripts/python.exe -I src/<x>.py`): `fit.py` (edge / level), `edgefit.py` (straight-line fit
of a roof edge), `zgrid.py` (max / p50 / spread grid), `demgrid.py` (bare earth), `iou_cells.py` (classes the
lidar-only cells of the IoU).

## Facts

- **Built 1960** as a first-year men's hall (all-male until fall 2018). CMU Housing: floors **First, Second, Third**,
  157 residents, traditional singles and doubles, a study room on each wing, a large central first-floor lounge (the
  "Schlounge"), and an elevated patio called the **"Schroof"**. Renovated 2025 (study rooms, lounge, air conditioning).
- **2024 addition: Margaret Morrison Street Neighborhood Commons** (Bohlin Cywinski Jackson, Pittsburgh; occupancy
  August 2024). CDFD: "sits on the plaza level and beneath the building's wings", a concrete structure that "slides
  into the space under the building wings", leaving much of the original concrete beams and columns exposed; a
  3-season patio and an indoor-outdoor fireplace. It is not entered from the residence hall. CDFD calls the
  original building's architecture modernist and angular, unique on campus. The 2024 lidar includes the Commons.
- No original architect found on the CMU pages.
- Sources (published, for the manifest):
  - https://www.cmu.edu/housing/our-communities/residences/hamerschlag.html (floors, capacity, Schlounge, Schroof)
  - https://cmu.edu/cdfd/buildings/hamerschlag-house/index.html (Commons: architect, plaza level under the wings, exposed concrete frame, 2024)
  - https://www.cmu.edu/housing/about-us/news/2018/hamerschlag.html (built 1960)
- **Google survey** (one render-lock burst, viewed only, nothing saved). Google Maps 3D obliques from headings 180
  (from the N), 0 (from the S), 90 (from the W) and 270 (from the E), plus two Street View panoramas (Sep 2022, from
  the NW corner on the Skibo Dr side). Headings 45/135/225/315 and top-down came back as blank grey tiles (the hill
  to the S puts low cameras inside the terrain) and were not retried. The 2022 Street View predates the Commons.
  - **Wing walls:** buff / tan brick (same family as Scobell and Welch next door). The **long faces are sawtooth**:
    a row of angled bays, each with a horizontal strip window set in a canted brick panel, separated by narrow
    full-height dark-brown recessed strips (vertical slots), three window rows (First / Second / Third). The 38.62
    roof edge (and the lidar edge) is the outer tip of the sawtooth; the wall between tips is set back. The facade
    pass should build the sawtooth inside the massing outline, not outside it.
  - **Ground storey (2022):** under each wing, an open storey of **square concrete columns** carrying a concrete
    beam / slab edge, with glazing recessed behind the columns (lobby / bike area) at the N end of the W wing. A
    concrete band (slab edge) separates it from the brick above. Since 2024 the Commons fills this storey at the N
    ends (glass and exposed concrete frame).
  - **Ends:** canted. The N end of each wing is a two-plane point (a long face rising to the inner corner, a short
    chamfer down to the inner wall); the S ends are canted too and largely hidden by trees.
  - **Roofs:** flat, light-grey pavers / membrane in a grid pattern, a light **coping** all round (lidar: edge returns
    0.1 m above the field), a few small hatches / vents / units (see Roof elements).
  - **Link:** a lower block between the wings with a light roof and a **chevron (pointed) front** toward the N deck;
    in the obliques its front reads as a curved / folded fascia.
  - **Deck:** a light paved deck at first-floor level wraps the N ends and the gap between the wings (Google 3D 2024,
    not in the 2022 Street View, where steps climbed between the wings): the Commons roof / "Schroof".

## Frame

Grid G: TH = +29.4 deg (CCW from east), the same as Boss and McGill House (just N).
- u = x cos + y sin runs **across** the wings (ENE). W wing u 265-280, link u 280-291, E wing u 291-306.
- v = -x sin + y cos runs **along** them. Larger v is north (toward McGill / Boss and Margaret Morrison St).
- Inverse: x = u cos - v sin, y = u sin + v cos.
- All long edges lean +0.15..0.3 m toward +u going N over 35 m at 29.4 (about 0.3-0.6 deg); each edge is placed from
  its own fit, so the polygons carry the lean.

## Massing (all heights Z = NAVD88 - 272)

Four closed prisms (92 triangles in all), n-gon caps triangulated in the script.

| Object | Plan (G) | Z | Evidence |
|---|---|---|---|
| `M_Wing_W` | hexagon: NW 265.22,-613.38 / N peak 278.62,-608.92 / NE 280.05,-612.98 / SE 279.77,-650.20 / S low 267.20,-654.30 / SW 265.07,-649.00 | ground-1 (24.14) → **38.62** | Roof p25/p50/p75 38.58/38.60/38.63 (8875 pts). `edgefit.py` on roof returns z 38.2-39.3: W edge 265.22 (v -614) .. 265.07 (v -648), \|res\| p50 0.04; E edge 280.02 (v -612..-623), 279.82 (v -640..-648). N edge v = -611.29 + 0.3324 (u - 271.5) (18.4 deg, \|res\| p50 0.03); NE chamfer u = 278.93 - 0.3530 (v + 609.8) (3 strips, \|res\| 0.03). S end under crowns: 0.5 m cells with planar roof-band returns (std < 0.08) give the W edge to v -649, a chamfer to a low point at (267.2, -654.3), then a S edge rising to the inner corner (slope 0.32; u 272 → -652.75, u 276 → -651.45 match the cells). |
| `M_Wing_E` | octagon (notched): SW 290.71,-650.80 / S low 299.60,-653.30 / notch 299.90,-648.30 and 303.60,-648.00 / SE 305.46,-644.00 / NE 305.78,-613.60 / N peak 292.53,-609.02 / NW 290.94,-613.84 | ground-1 (24.13) → **38.62** | Roof p50 38.60 (6674 pts). W edge 290.92 (N) / 290.75 (S); E edge 305.80 (v -612) .. 305.48 (v -642), \|res\| p50 0.04. N edge v = -611.19 - 0.3456 (u - 298.8) (19.1 deg); NW chamfer u = 292.27 + 0.3283 (v + 609.8). S end: S edge falls E from the inner corner (cells: u 293 -651.7, u 295 -652.5, u 297-299 -653.2), a **notch** N along u 299.6-299.9 to v -648.3 (cells: roof to u 299.5 for v -652..-649, to u 303.5 at v -647.5), then a chamfer to the E edge at v -644. OSM has the same notch (vertices 8-10). The E half of this end is under 40-50 m crowns: +-1 m. |
| `M_Link` | pentagon: chevron N edge, peak 285.30,-624.30, ends v -626.1 at the wing faces; S edge v -638.95 | ground-1 (27.92) → **34.04** | Roof p50 34.04 (1488 pts, p5-p95 33.98-34.12); a 1 m band at 33.62 along the N chevron (v -626..-625: fascia / canopy edge) and 34.28 at the S edge (parapet). N edge 3rd-extreme per 1 m strip: -626.1 (u 280) → -624.38 (u 285) → -626.11 (u 290); S edge 3rd-extreme median -638.91. Its sides run under the wing walls. |
| `M_Deck` | u 264.15..306.45, v -608.27 S to -624.5 (W of u 280), -626.0 (u 280-290.9), -620.5 (E of u 290.9) | ground-1 (24.04) → **29.62** | Deck p50 29.62 between the wings (1100 pts). N edge v -608.27 (`edgefit`, u 265-306, \|res\| p50 0.04, level); W edge 264.15 for v -609..-624 (a 1 m strip W of the W wing; at v -625..-627 it widens W to u 261.5, a landing); E edge 306.45 for v -609..-620 (trees S of that). Between the wings its returns stop at v -620 only because the deck is < 1.5 m above the interpolated DEM there; it is taken back to the link front (Google 3D shows the deck reaching the link). |

**Grade** (DEM, bare earth; interpolated under the building). The site climbs S and E:
- N edge of the deck (v -608): 25.2 all along (25.1-25.4). Deck sits **4.4 m** over it there.
- W side of the W wing: 25.6 (v -615) → 26.5 (-622) → 27.8 (-630) → 28.2 (-638) → 29.6 (-650) → 30.0 (-654).
- Courtyard between the wings S of the link (v -640..-650): **32.6-32.8**, i.e. only 1.3 m below the link roof:
  the link is set into the hill (its floor must be near the deck / first-floor level, ~29.6).
- E side of the E wing: 26.0 (v -615) → 27.5 (-622) → 30.0 (-632) → 34-36 (-640) → 38-40 (-650): steep bank to
  the SE (trees).
- So the open column storey is a full storey at the N ends and runs into the hill toward the S ends.

**Floor heights (estimate, for the facade pass to check against window rows):** first floor at the deck level
**29.6**; three residence floors of about **3.0 m** (First 29.6-32.6, Second 32.6-35.6, Third 35.6-38.6 incl. roof
slab and the 0.1 m coping). The column storey below the First floor: from grade (25.2 at the N ends) to the slab
underside (~29.3), about 4 m at the N ends (Street View 2022: a tall open storey with square concrete columns under the
N end of the W wing). Window rows read as roughly sill 30.5 / 33.5 / 36.5 (+-0.4, not measured).

**Key world points (x, y):**

| Point | G (u, v) | World (x, y) |
|---|---|---|
| W wing NW | 265.22, -613.38 | 532.17, -404.19 |
| W wing N peak | 278.62, -608.92 | 541.66, -393.72 |
| W wing NE (chamfer foot) | 280.05, -612.98 | 544.90, -396.56 |
| W wing SE (inner) | 279.77, -650.20 | 562.93, -429.12 |
| W wing S low point | 267.20, -654.30 | 553.99, -438.87 |
| W wing SW (chamfer top) | 265.07, -649.00 | 549.53, -435.29 |
| E wing NW (chamfer foot) | 290.94, -613.84 | 554.81, -391.96 |
| E wing N peak | 292.53, -609.02 | 553.83, -386.98 |
| E wing NE | 305.78, -613.60 | 567.62, -384.47 |
| E wing SE | 305.46, -644.00 | 582.26, -411.11 |
| E wing notch E / N | 303.60, -648.00 / 299.90, -648.30 | 582.61, -415.51 / 579.53, -417.59 |
| E wing S low point | 299.60, -653.30 | 581.72, -422.09 |
| E wing SW (inner) | 290.71, -650.80 | 572.75, -424.28 |
| Link N peak / S edge centre | 285.30, -624.30 / 285.30, -638.95 | 555.03, -403.84 / 562.22, -416.61 |
| Deck NW / NE | 264.15, -608.27 / 306.45, -608.27 | 528.73, -400.26 / 565.59, -379.50 |
| W wing centre / W face mid | 272.50, -631.00 / 265.15, -631.00 | 547.17, -415.96 / 540.76, -419.57 |
| E wing centre / E face mid | 298.30, -629.00 / 305.64, -628.00 | 568.66, -401.56 / 574.57, -397.08 |
| Building centre | 285.50, -631.00 | 558.49, -409.58 |

**Roof elements (lidar, too small for the massing; facade pass `HAMERSCHLAG_HOUSE_ROOFS`):**
- W wing: unit u 273.6-274.6, v -636.7..-634.7, top 39.5 (0.9 m); stack / vent u 276.2-277.4, v -635.7..-635.1, top
  40.1 (1.5 m); unit u 273.6-274.3, v -630.4..-629.7, top 39.6 (1.0 m). World centres 550.87,-419.27 / 553.07,-417.69 /
  547.94,-414.49.
- E wing: unit u 293.9-295.0, v -636.5..-635.7, top 40.1 (1.5 m); unit u 296.4-296.9, v -630.3..-629.9, top 39.6
  (1.0 m). World centres 568.84,-409.61 / 567.81,-403.30. Google 3D also shows small white hatches / skylights in a
  row along each wing roof.
- Coping: roof returns within 0.8 m of the edges p50 38.70-38.71 vs field 38.59-38.60: a ~0.1 m raised light coping.

Materials used in the massing (names shared with other heroes):
- `MAT_BuffBrick`: wing walls (buff / tan brick). The column storey and slab edges should become `MAT_Concrete`,
  the recessed vertical slots dark brown, the Commons glazing `MAT_Glass`.
- `MAT_Concrete`: deck, link walls (link and deck tops are concrete / pavers; the link roof uses `MAT_RoofMembrane`).
- `MAT_RoofMembrane`: wing and link roofs (light-grey pavers in Google 3D; lighten if needed).

## Not modelled (lidar-checked)

- **Tree crowns:** huge canopy (40-55) over the S ends of both wings and the whole SE / E side (u 299-315,
  v -620..-660), overhanging the E wing's E edge for v < -642 and the roof at u 304.5-305.2 (41-43). `iou_cells.py`
  classes 356 of the 487 lidar-only cells TREE.
- **Rounded dense crown W of the W wing** (u 256-263.6, v -628..-642, top 31.2-32.2, 3.4-4 m above grade, planar
  in-cell returns but a round organic outline): read as a clipped tree, not a structure. Uncertain: if Street View
  shows a canopy / pavilion there, it is landscape, not this building.
- **Low strips W of the W wing** (u 258-263, v -612..-624, z 28-29, 2-3 m over grade): retaining walls / steps /
  shrubs along the path between Scobell and Hamerschlag. Landscape.
- **E of the deck** (u 307-311, v -609..-618, flat 27.1-28.7, 2.5 m over grade): steps / landing down to the E path.
  Landscape.
- **N of the deck** (v -602..-606): McGill's and Boss's S rakes / eaves (33-36) past their OSM outlines, and
  McGill's courtyard shed at 26.5. Not this building; the 13 DSM-only cells along v -605.5 are smear in the 2 m gap.
- Henderson House roof (40-42) at u 258-264, v -641..-653 (inside its OSM outline) and way/27591674 at u 311+.

## Lidar check (hero.py verify, `hero/verify.json`)

```
iou_lidar_tolerant 0.7679 (gate 0.95: waived, see below)      roof_residual_median_abs 0.01
roof_residual_p95_abs 0.12                                      roof_bias_median -0.01
cells_lidar_only_beyond_1m 512                                  cells_model_only_beyond_1m 2 (target 0: missed, explained)
iou_osm 0.813                                                   model_max_z 38.62 vs dsm_max_in_footprint 54.59 (tree)
triangles 92 (shadow 92, collider 92)
```

- **IoU waiver** (recorded with `--accept-iou`): the lidar-only cells are tree crowns (356 of 487 by
  `iou_cells.py`), neighbours' roofs and eaves past or inside their own outlines (Henderson 46, Boss 7, McGill 7,
  way/27591674 4, plus ~33 Boss/McGill eave cells along v -602..-606), DSM smear in the gap to McGill (13), and the
  rounded crown W of the W wing (~30). No planar structure at this building's levels is left out.
- **Model-only cells (2):** (553, -397) on the deck between the wings and (562, -412) on the link roof. Both have
  lidar returns on the modelled surface (deck 29.6, link 34.0); they fall out of the structure mask only because the
  deck / link stand 2.1-2.3 m above the interpolated DEM there (mask threshold 2.5 m). Real, keep.
- Worst roof cells (model 38.62 vs DSM 38.8-39.6) are the small roof units listed above.

## Uncertainties

- S ends of both wings: read through gaps in the canopy (+-0.5 m for the W wing, +-1 m for the E half of the E wing,
  where only the OSM notch and a few planar cells constrain it).
- The link's floor level and its S wall (faces a courtyard at 32.7, 1.3 m below its roof): check Street View / the
  Commons photos; the facade pass may need a retaining wall or a sunken court.
- What is glazed Commons vs open columns under each wing today (2024): the CDFD page says the Commons is under the
  wings at plaza level; the 2022 Street View shows open columns. The facade pass should look for 2024+ imagery.

## Facades (pass 2, `src/facades.py`)

Re-runnable: `"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b blender/hamerschlag_house.blend --python
blender/reference/hamerschlag_house/src/facades.py`. It re-execs `massing.py` (no verify / save), splits each wing,
rebuilds every other child collection of `HAMERSCHLAG_HOUSE`, adds box UVs (1 unit = 1 m), runs the lidar check and saves.
Comparison renders (EEVEE, `--hide-ref`): `renders/facades/{A,B,N,WLOW,COURT,AIRW,AIRN,AIRSE}.png`.

**Evidence** (one render-lock burst; viewed only, nothing saved or traced):
- Street View Sep 2022, pano A on Skibo Dr at world (516.7, -405.8), heading 120 (W face + N end of the W wing), and
  pano B at (523.7, -410.4), heading 20 (the NW corner). Both predate the 2024 Commons.
- Google Maps 3D from the W (heading 60), from behind Boss / McGill (heading 151) and between the wings (heading 155).
  Diagonal headings (60 / 151 / 155) loaded this time with a low `a` value in the URL (20-75); they need ~10 s to draw.
- Street View coverage E of the building is only Gladstone Rd (2011, trees): no eye-level view of the E or S faces.

**What was built:**
- **Massing split** (still the shadow source, still lidar-true at the top): each wing is now `M_Wing_<W|E>_Core`
  (column-storey enclosure, outline inset 1.6 m, ground-1 → 28.95), `_Slab` (full outline, 28.95 → 29.60: the concrete
  slab edge under the brick), `_Rooms` (29.60 → 38.00, long faces inset 0.90 m behind the sawtooth) and `_Roof` (full
  outline, 38.00 → 38.62; its soffit shows in the notches). `M_Deck` and `M_Link` are unchanged.
- **Sawtooth long faces** (all four, `FACADE_W`, `FACADE_E`, `FACADE_COURT`): 10 teeth per face (pitch 3.56 W/E, 3.72
  courtyard faces; one room per tooth). Each tooth = a canted buff-brick panel running from the tip (on the lidar edge) back
  0.90 m to the S, with one 2.0 x 0.6 m three-light strip window per floor near its N end (sill floor + 1.05), and a
  dark-brown step face turned to the N holding one 0.5 m tall window per floor (two lights). Floors 29.62 / 32.62 / 35.62.
  Windows are left out where the sill would be under grade + 0.3 (the courtyard at 32.7, the SE bank) or under the link
  roof (+0.15).
- **Ends** (`FACADE_N`, `FACADE_S`): blank buff brick, proud 0.10, with a 1.7 m dark-brown slot holding two columns of
  tall windows on the N face of each wing (pano A) and, assumed by symmetry, on the S edges. Chamfers and the E wing's
  notch faces are plain brick.
- **Column storey:** square 0.45 m concrete columns under every second tooth tip and the corners where the storey is open
  (grade under 28.65 and outside the Commons), glazed storefront on the inset core. With the DEM the storey is only open at
  the N ends (now the Commons) and briefly S of it; the S halves are buried by the rising grade, so few columns survive.
- **2024 Commons** (deck block): glazing at grade on its N, W, E faces and on its S walls under the wings, light mullions
  every 1.5 m with a transom, exposed concrete columns every ~6 m, a concrete fascia to the deck top, one double door
  centred on the N face (assumed). Guard rail (posts, two mid rails, top rail at 1.07 m) on the deck's N, W and E edges.
- **Link:** glazed pointed N front from the deck to 33.34 with mullions every 1.2 m and a light concrete fascia to the
  roof (the lidar's 33.62 band), doors by the peak; S wall on the courtyard in brick with a concrete cap.
- **Roofs** (`ROOFS`): 0.30 m concrete coping 0.10 m over each roof (lidar edge returns 38.70-38.71), the five lidar
  roof units (`MAT_AHU`), three low hatches per wing (0.15 m: the lidar shows no bump) and four small vent pipes.
- No sign found in any view (none modelled).

**Materials (8):** `MAT_BuffBrick`, `MAT_BrickBrown` (step faces / slots), `MAT_Concrete`, `MAT_RoofMembrane`,
`MAT_GlassDark` (all glazing), `MAT_MullionSilver` (light frames), `MAT_RailSteel`, `MAT_AHU`; all shared names/colours.

**Check:** 11,324 triangles (shadow 206, collider 8,456); verify (with the massing waiver): iou_lidar_tolerant 0.7688
(was 0.7679), roof median 0.02 (coping at 38.72 vs lidar edge 38.70; was 0.01), p95 0.12, bias -0.01, lidar-only 510
(was 512), model-only 2 (unchanged, the deck / link cells), model_max_z 40.10 (the lidar's 40.1 roof unit).

**Open / assumed (for review):**
- Sawtooth direction: the step faces turn N (pano A sees them face-on from the NW; the strip windows look foreshortened).
  Assumed the same on the courtyard and E faces (no eye-level view).
- Strip windows: 3 lights each; one light hinges out (awning) in pano B, modelled closed.
- How the Commons meets the open column storey (the 2022 views show open columns and a recessed glass lobby at the N end
  of the W wing; the 2024 lidar puts the deck 1 m W of the W face), and its door positions, are not seen in any image.
- The link floor is taken at the deck level (29.62); its courtyard wall shows only ~1.3 m above grade.
