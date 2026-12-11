# 4618 Henry St. (`henry_4618`, OSM way/543159705): massing notes for the facade pass

CMU offices in a converted 19th/early-20th-century brick rowhouse on the S side of Henry St, between the
INI building (4616 Henry St, S/SW, behind a 1.5 m gap) and the flat-roofed **4620 Henry St** block (E, party wall).
Two and a half storeys plus a raised basement; not the "1-2 storeys" of the brief: the lidar eave is 6.84 m above
grade and the ridge 9.52 m, with a full third floor in a flat-roofed rear addition.

## Scope decision: way/543159694 is NOT part of this hero

The parcel note said 543159694 might be a wing. It is a separate building: a taller (h 10.4-10.9 parapet), flat-roofed,
three-storey tan-brick block with its own recessed red-brick entrance and a **"4620 Henry St" sign** at its corner
(Street View Nov 2024); Google lists Project Olympus / Wise Telemetry / Speak Y'all on it. It shares the E party
wall at u 6.9. Do **not** add it to `--hide`. Only way/543159705 is replaced. (OSM's own 4620 tag on way/543159704
further E looks wrong: Google numbers that block 4622/4624.) OSM's 543159705 outline is ~0.6 m too far E and
~1 m too narrow; the model follows the lidar.

## Frames

- World: X east, Y north, Z = NAVD88 - 272 m.
- Grid G (all numbers below): origin O = (-212.818, 131.278) (OSM SW corner), rotated +5.28 deg:
  `x = OX + u cos - v sin`, `y = OY + u sin + v cos`. +u = ENE (toward 4620), +v = NNW (toward Henry St).
- h = Z - 6.40 (6.40 = ground median; DEM 6.0-6.9 around the house, falling ~0.6 m to the E). Front sidewalk
  ~6.2-6.4, model base Z 5.62.

## Massing objects (`HENRY_4618_MASSING`, src/massing.py, 132 tris)

| Object | Extent (G) | Heights (h) | Notes |
|---|---|---|---|
| `M_Main_Walls` | u -0.50..6.88, v 5.50..16.00 | gable top under the roof | W gable wall + party wall E |
| `M_Main_Roof` | u -0.62 (W rake)..6.88, v 5.42..16.58 | back eave 6.86, ridge v 10.90 / 9.52, front eave 6.84 | 25.3 deg front, 25.7 deg back, 0.22 m slab |
| `M_Rear_Addition` | u 0.30..6.88, v 5.50..10.96 | shed roof 9.10 (S) -> 9.50 (meets ridge) | third floor on the back slope; W strip u -0.62..0.30 of the back slope stays exposed |
| `M_Chimney` | u -0.12..0.56, v 12.62..13.52 | top 9.60 | on the front slope at the W wall (light grey / painted) |
| `M_Dormer` | u 2.86..4.35, v 12.30..14.52 | top 9.15 back / 9.05 front | small shed dormer, face at v 14.52 toward Henry St |
| `M_Ell_Walls` / `M_Ell_Roof` | u 1.60..6.88, v -0.42..5.55 (roof from v -0.53, W eave u 1.48) | W eave 6.73, ridge u 4.67 / 8.36, E 7.30 at the party wall | 27 deg W slope, 26 deg E slope |
| `M_Ell_FlatPatch` | u 5.12..6.88, v 2.32..5.45 | 8.17 | flat patch on the E slope of the ell (membrane) |
| `M_LeanTo` | u -0.55..1.65, v -0.15..4.75 | 3.94 (W) -> 3.48 (E) | one storey; roof deck behind a solid parapet; open at grade v 4.75..5.5 (no returns) |

World corners: main SW (-213.82, 136.71), SE (-206.47, 137.39), NE (-207.44, 147.84), NW (-214.79, 147.16);
ell SW (-211.19, 131.01), SE (-205.93, 131.49); lean-to SW (-213.35, 131.08). Door centre ~(-208.91, 147.71).

## Lidar fits (src/fit.py; robust LSQ, inliers / median |res|)

- front slope h = 14.671 - 0.0004u - 0.4722v (232, 0.019); back slope h = 4.272 + 0.0716u + 0.4819v (33, 0.021)
- addition h = 8.684 - 0.0065u + 0.0748v (247, 0.018)
- ell W h = 5.969 + 0.5119u (141, 0.022); ell E h = 10.698 - 0.4941u (42, 0.013); flat patch 8.17 (20, 0.017)
- lean-to h = 3.816 - 0.206u (62, 0.05: a parapet/deck, noisy)
- front wall: facade returns v 15.66 / 15.87 / 16.00 (p10/50/90) at h 2-4.2 -> wall v 16.00, eave v 16.58
  (0.58 m cornice overhang).

## Verify (hero/verify.json)

roof median 0.034 m, p95 0.278 m, bias -0.03, 0 model-only cells. `iou_lidar_tolerant` 0.429 because the 6 m ring
around a 7.4 m wide house is mostly neighbours: src/iou_cells.py labels all 234 lidar-only cells (105 the 4620 block,
42 INI incl. its NE corner at u < -0.95 / v < 0.95, 85 street-tree crown over the front yard, 2 DSM-only) ->
masked tolerant IoU 1.000. Verified with `--accept-iou` (reason recorded in verify.json).

## Elevations for the facade pass

Material: painted brick, tan / khaki on the front (`MAT_BrickPaintedTan`), a greyer taupe on the W side; the ell
upper wall and lean-to read lighter cream (Street View Nov 2020). Grey shingle roofs, dark membrane on the flat roofs.

- **N / front (Henry St), v 16.00, u -0.50..6.88.** Three bays. Raised basement: a brick/stone base ~0.9 m high
  along the front. Ground floor: entrance in the **E bay** (door ~u 5.0-5.9) up a 5-6 riser red-brick stoop with a
  black rail, glazed wood door with sidelight-like narrow transom and a small dark flat metal hood above it; house
  number "4618" on the wall just W of the door; two tall 2-over-2 windows in the middle and W bays. Second floor:
  three tall windows over the three bays. Simple cornice / fascia at the eave (v 16.58, h ~6.84). Low ledge / bench
  with wooden posts in front of the W windows at grade. Paved (brick) forecourt to the sidewalk; a street tree
  crown overhangs the front (lidar), the trunk stands in front of 4620.
- **Front roof slope:** shed dormer (one window, facing N) centred u 3.6; chimney at the W end, v 12.6-13.5.
- **W gable (u -0.50, faces the INI / Zebina Way parking lot):** gable with one small attic window under the
  peak (v ~10.9, h ~8.0); first and second floor windows only at the N (front) end; mostly blank middle with a
  downspout and a wall lamp; a basement areaway / stair with a metal railing at grade near mid-depth; the rear
  addition's W face (u 0.30, above the back slope) has one window.
- **Rear ell W face (u 1.60) above the lean-to:** two second-floor windows; ell roof slopes down toward the W.
- **Lean-to W face (u -0.55):** two windows, solid parapet with a light cap at h ~3.9 (roof deck behind).
- **S (rear, v -0.42 / -0.15):** faces the 1.5 m gap to INI; hardly visible. Keep simple.
- **E:** party wall against 4620 (its parapet h 10.8 is higher than every part of 4618): never visible, no detail.

## Sources

- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024) via ref.json.
- Google Street View, Henry St, Nov 2024 (front, "4618" by the door; "4620 Henry St" sign on the E block) and
  Zebina Way lot, Nov 2020 (W elevation). Google Maps top-down / 3D (reference only, not traced).

## Uncertainties

- Ell roof form: the lidar shows a W slope to an off-centre ridge and a short E slope; the flat patch at v 2.3-5.4 may be
  a deck or a flat infill.
- The lean-to roof "slope" is a parapet + deck read by sparse points; treat it as a flat deck behind a parapet at ~3.9.
- Window counts on the W side come from a single 2020 Street View view at distance.
- Year / architect not found; typical Oakland brick rowhouse, c. 1890-1910.

## Facades (src/facades.py)

Re-runnable: re-execs massing.py, recolours it, rebuilds `HENRY_4618_FACADE_N / W / S`, `_ENTRY`, `_ROOFS`,
`_TRIM_DETAIL` (cm_collide 0) and `_SIGN_DETAIL`, adds box UVs, runs the lidar check and saves. Skins sit proud of the
massing faces (front 0.12 m, W gable 0.08, rear parts 0.06) with openings recessed back to the glass at 0.01 m, so the
massing stays the shadow / collider source and the lidar fit is unchanged.

**Evidence** (Street View Nov 2024, reference only):
- pano `IyXG-nqScURsIjF_Roa8nQ` (local -207.2, 159.3), heading 178, vertical fov 70, pitch +14: the front nearly
  head-on. Calibrated on the front width (u -0.50..6.88 = 304 px) with a pinhole model (camera 2.25 m above the
  forecourt, 11.6 m from the wall). Roughly +-0.1 m across and +-0.15 m up.
- pano `DD552HJDPsp_PJXPAfWgIQ` (local -219.5, 158.3), heading 150: the NW corner (front and W gable).
- pano `6lWVxcHP5GtqhsvP7mD-YQ` (local -229.0, 157.4, at the INI lot), heading 105: the W gable, dormer, chimney,
  rear addition, ell and lean-to.

**Front (N, Henry St).** Heights are above the forecourt, ZF = 6.26.
- Tan brick wall over a concrete basement plinth (top +1.06).
- Ground-floor windows u 2.84-3.91 and 0.71-1.79, +1.62 to +4.07: tall 1-over-1 sashes with brown frames,
  stone sills and brown-painted flat lintels.
- Three second-floor windows centred u 5.70 / 3.37 / 1.25, 0.95 m wide, +4.90 to +6.32 (a half-storey under the eave).
- Entrance in the E bay:
  - painted surround u 4.74-6.55: two posts, a lintel to +4.23 and a flat hood;
  - recess with cream side panels;
  - glazed wood door u 5.33-6.16 with its sill at +1.20, and a transom light;
  - "4618" (`SIGN_1`) on the brick just W of the door at +3.03.
- Red-brick stoop u 4.72-6.88: 6 risers of 0.197 m, a 0.85 m landing and 0.28 m treads, ending at v 18.37. Black
  rail on its W side.
- Bench along the plinth in front of the W windows: two dark posts and a plank.
- Boxed brown cornice: soffit at h 6.58, fascia to the lidar eave v 16.58, a frieze band, and an end cap at the W
  rake.

**W gable** (grey-painted brick, `MAT_PaintedMasonry`):
- One attic window under the peak (v 11.3, h 7.25-8.25).
- Downspouts at both corners, two meter boxes with conduit near the front, and a wall lamp at v 13.3.
- Correction to the massing notes: the 2024 views show **no** first- or second-floor windows on the W wall near the
  front; the wall is blank.
- Light-wood bin enclosure at the front corner, about 1.9 m high: a front panel plus a side gate at u -1.40, v
  13.2-15.75.

**Rear parts:**
- Rear addition W face: one window at v 6.2, sitting above the back slope.
- Ell W face: two second-floor windows (v 3.6 and 1.3, h 4.3-5.8). Over the open passage at v 4.75-5.55 it runs
  down to grade.
- Lean-to W face: two windows, plus a light parapet cap on its W and N edges.
- Main back wall over the passage: skinned plain.
- Remaining S and E faces: recoloured only (they face the 1.5 m INI gap or the 4620 party wall).

**Roofs:**
- Main block: W rake board and back-eave gutter.
- Ell: W-eave gutter.
- Chimney (grey-painted): corbel course, concrete cap and flue.
- Dormer: grey cheeks, a front window and a dark fascia.
- Rear addition: dark coping on its W and S edges.

**Massing recolour:**
- Every massing wall face not facing Henry St is `MAT_PaintedMasonry`, as are the chimney, the dormer and the
  rear parts.
- The roof-trim slot (rake ends, eave fascia, slab undersides) changed from `MAT_TrimWhite` to `MAT_TrimDark`: the
  real cornice and rakes are brown.

**Materials (8, the pack budget):** `MAT_BrickPaintedTan`, `MAT_PaintedMasonry` (0.66 grey), `MAT_RoofShingle`,
`MAT_RoofMembraneDark`, `MAT_TrimDark` (dark brown 0.22/0.16/0.11), `MAT_GlassDark`, `MAT_Concrete`, `MAT_BrickRed`.
Approximations made to stay within 8:
- The door surround is blue-grey in reality and modelled in `MAT_TrimDark`.
- The light-wood enclosure uses the tan brick material.

**Stats / verify:**
- 1302 triangles, 8 materials, 27 objects.
- SHADOW 132 tris, COLLIDER 851 tris; stats ok.
- Verify unchanged from massing: roof median 0.034, p95 0.278, bias -0.03, 0 model-only cells, tolerant IoU 0.4293
  (same `--accept-iou` waiver), ok true.

**Renders** (`renders/fac_front.png`, `fac_nw.png`, `fac_w.png`): EEVEE, eye 1.6 m above the terrain at the three
pano spots. They match the panos for bay rhythm, window proportions, stoop, cornice, the grey W gable with its
attic window and fixtures, the bin enclosure and the rear windows.

**For the integrate step:**
- `data/signs.json` (a shared file, not edited here) should get `"henry_4618": { "SIGN_1": { "style": { "font":
  "sans", "colour": "#2a2622", "background": "none", "align": "center" }, "source": "Street View Nov 2024 head-on:
  dark numerals '4618' on the brick W of the door" } }`. Without it, the hero default draws light numerals.

**Still open / assumed:**
- Rear S-side openings are unknown. The NOTES' basement areaway on the W side is not visible behind the enclosure
  and is not modelled.
- The bench construction is read from a single view.
- The stoop's projection is estimated (about 2.25 m beyond the wall).
