# Mellon Institute: massing notes (pass 1)

OSM way/25795368 (with building:part relation 20147694). 4400 Fifth Ave at S Bellefield Ave, CMU (Mellon College of
Science). Benno Janssen / Janssen & Cocken, 1931-37, dedicated May 1937. Neoclassical limestone temple block on a
granite platform: 62 monolithic Ionic limestone columns all round, each over 36 ft (11 m) tall, about 6 ft (1.83 m)
across at the base and 5 ft (1.52 m) at the top, about 62 t each. Eight storeys, three of them below grade. Flat roofs.
In plan it is "a hollow trapezoid with center and connecting wings forming a cross", which makes four interior courts
lined with glazed ivory terra cotta (over 1000 windows). The street facades are close to the long flank of the Parthenon.

Script: `src/massing.py` (re-runnable, saves the .blend). `src/run.sh` rebuilds the massing and prints the verify metrics.
`src/uvgrid.py`, `line.py`, `edges.py`, `fit.py`, `gaps.py`, `corner.py`, `dsm_img.py` and `prof.py` are lidar analysis helpers
(not part of the model). `_pts.npy`/`_dem.npy`/`_dsm.npy` are scratch copies of the ref.json arrays.

## Frame

The model is built in a plan frame rotated by TH = 12.3 deg (CCW from east). u runs ENE along Fifth Ave and v runs NNW,
so the largest v is the Fifth Ave front:

    x = u cos TH - v sin TH,   y = u sin TH + v cos TH        (the helper W(u, v) in massing.py)

The plan is **symmetric about u = UC = -434.38**. The W (Bellefield) and E (Dithridge) faces both lean outward toward Fifth
Ave at K = 0.1196 (6.8 deg), so each half-width is `h(v) = h220 + 0.1196 (v - 220)`. The trapezoid is 84.7 m wide on
Fifth Ave, 64.4 m on the south alley and 85.3 m along the slanted sides. Outer, attic, court and spine centrelines agree
within 0.15 m. The OSM outline is the same trapezoid to within about 0.5 m.

## Volumes (MELLON_INSTITUTE_MASSING, 37 objects, 712 tris)

| object | what | plan | z |
|---|---|---|---|
| M_Base | limestone block, cornice outline O to court envelope Q (a ring) | O: v 177.55..262.2, h220 37.3, 5 m 45-deg corner chamfers | -1.0 .. 28.2 (entablature roof) |
| M_Cornice | blocking course on the entablature (cornice lip folded in) | outer 1.9 m of O | 28.2 .. 29.03 |
| M_Attic | attic storey, set back from the cornice line | A: v 182.75..256.65, h220 32.0, 2.5 m chamfers (inset 5.2 S, 5.3 W/E, 5.55 N) | 28.2 .. 31.3 (gutter) |
| M_AtticParapet | attic parapet | outer 1.0 m of A | 31.3 .. 32.3 |
| M_AtticRoof | quarry-tile hipped ring rising inward 0.15/m | from 3.1 m inside A to Q | 32.92 at its outer edge to 34.02 at the courts |
| M_Spine | centre wing between the two courts | u -443.1..-425.55, v 193.1..246.15 | -1.0 .. 34.25 |
| M_Link_W / M_Link_E | low connecting wings across each court | v 213.9..230.4, court wall to spine | to 16.9 / 16.86 |
| M_Link_*_Hi | their raised middle strip | v 220.0..224.5 | to 20.48 |
| M_Link_*_ParS/ParN | 1 m parapets at their court ends | | 17.5 / 17.4 |
| M_CourtNW_Low | one-storey infill in the NW court only | v 230.4..239.7 | to 4.17 |
| M_PH, M_PH_Fans, M_PH_E | grey spine penthouse, its fans, and a low plant strip | u -443..-433, v 203.6..225.6 | 39.1, fans 40.9, strip 35.5 |
| M_Plant_S/SE/NE | small plant on the spine | see script | 35.5-38.6 |
| M_Duct_* | the big white ducts (round in reality, boxes here): two towers, an E-W run at v 234.6, a run along the N wing at v 250, NW leg | see script | 36.9-37.4 |
| M_Platform | granite platform/podium (a U round the block, never over the courts) | Fifth Ave terrace to v 271.0; ledges on Bellefield and Dithridge to h220 40.65 (about 3.3 m beyond the cornice); south pads v 169.2..173.6 at both ends (u < -451 and u > -416) | -1.0 .. 10.95 |
| M_Steps_N | entrance steps (one stepped solid) in the middle of the Fifth Ave front | u UC±14.3 (after review), v 262.2..266.0 | 12.78 down to 10.95 in 8 risers (0.229 / 0.475) |

Court envelope Q: v 193.1..246.15, h220 21.7. The **W court** runs from the W court wall to the spine and the **E court**
mirrors it. The connecting wings split each into a N and a S light court, giving four courts. The court floors are at
grade -0.3 (SW, SE, NE) and rise to about 2.4 at the north end of the NW court.

World corners (x, y) of the cornice outline before the chamfers: SW (-493.72, 74.07), SE (-430.75, 87.80), NE (-438.89, 172.67),
NW (-521.64, 154.62). Face centres: N/Fifth (-480.27, 163.65), S/alley (-462.23, 80.94), W/Bellefield (-507.72, 114.47),
E/Dithridge (-434.83, 130.36). Spine corners: (-474.07, 94.27), (-456.92, 98.01), (-468.22, 149.84), (-485.37, 146.11).

## Heights (lidar point medians; the DSM reads 0.1 higher because it is max-surface)

- Grade: Fifth Ave sidewalk 9.2 (W end) to 10.0 (E end). Bellefield Ave 6.4 (S) to 8.8 (N). Dithridge St 8.2 (S) to 9.7 (N).
  South alley 5.2-6.9. Courts -0.3.
- Granite platform 10.90-10.95 (11.2 on a low wall along the south pads' outer edge).
- Stylobate / loggia floor 12.78. On most of each face the stylobate edge is a sheer 1.85 m drop to the platform; only the
  Fifth Ave centre has steps.
- Entablature roof 28.2; cornice lip 28.42 (outer 0.85 m); blocking course 29.03 (0.85..1.9 m in).
- Attic face 5.2-5.55 m inside the cornice line; parapet 32.3 (1.0 m); gutter 31.3 (about 1.0-3.0 m in); quarry-tile
  slope from 32.92 rising 0.15/m to about 34.0 at the courts.
- Spine roof 34.25. Penthouse 39.1, with fans to 41.8.

## For the facade pass

- **Colonnade (all four faces).** Columns stand on the 12.78 stylobate between solid corner pavilions (antae). Each
  pavilion carries the 45-deg chamfer (5 m legs; the chamfer face is about 7 m). The columns are free-standing in front of a
  recessed wall. Lidar sees the loggia floor under the entablature on the N face only, where the back wall is about 3.9 m
  behind the cornice line (v 258.3). Assume the same depth elsewhere and check it in Street View. Count: 62 in total. My
  best guess from the Parthenon-flank proportions is 17 on each long face (N, W, E) and 11 on the S face; confirm by
  counting. Column height: shaft over 36 ft (about 11 m), Ionic base and capital, diameter 1.83 m at the base to 1.52 m at
  the top. The architrave soffit is at about 24.2 (the entablature is about 4.2 m: architrave, a frieze with the
  inscription "MELLON INSTITUTE" on Fifth Ave, then the cornice). The window wall behind the columns has three tiers of tall
  windows, one bay per intercolumniation, in dark metal (aluminium) frames.
- **Podium.** Rusticated limestone/granite podium wall below the platform. It is about 4.5 m high on Bellefield (S end)
  and drops to about 1 m at the NE, with doors at sidewalk level on Bellefield. On the S alley the wall runs straight
  down to the alley at about 5.7 and has a loading-dock opening (dock zone u -451..-416). An areaway about 4 m wide
  separates the S face from the two raised south pads.
- **Fifth Ave entrance.** Steps in the middle (22 m wide) lead down from the stylobate to the platform. From the platform a
  wide granite flight descends to the sidewalk; it is lower than 1.5 m above the bare earth, so the lidar does not see it
  and it is not modelled. Street View (Mar 2024) shows the flight.
- **Attic storey.** Plain limestone with a coping, set back about 5.3 m. Its quarry-tile roof is beige.
- **Courts.** Glazed ivory terra cotta walls with dense regular windows (8 floors from about -0.3 to 34). The connecting
  wings have flat roofs.
- **Roofs.** The entablature roof is red-brown in imagery (MAT_RoofMembraneRed); the spine roof is red-brown too. The
  penthouse is grey and the ducts are white.
- Materials: MAT_Limestone (walls, columns, entablature, attic, parapets), MAT_Granite (platform, steps),
  MAT_TerraCotta (court walls), MAT_QuarryTile (attic roof), MAT_RoofMembraneRed / MAT_RoofMembrane, MAT_MetalGrey,
  MAT_WhiteMetal.

## Lidar check (hero/verify.json)

iou_lidar_tolerant 0.9823, roof_residual_median_abs 0.115, roof_residual_p95_abs 0.99, roof_bias_median -0.111,
cells_lidar_only_beyond_1m 107, cells_model_only_beyond_1m 14.

- The 14 model-only cells are on the platform at the NW corner (-524..-521, 152..156) and on the Fifth Ave terrace
  (-504, 164). The raw points there are platform at 10.9-11.2 and the DSM reads 10.97-11.19, so the model matches within
  0.2 m. The DEM is 8.7-8.95, so the platform stands 2.0-2.5 m above it: model coverage counts above 2.0 m and lidar
  coverage only above 2.5 m. This is a threshold artifact, not a model error.
- The 107 lidar-only cells are the street trees along Bellefield Ave (the 1 m cells have 0.4-3 m point spread at
  11-16 m), the tree at the NE corner and clutter in the south loading-dock zone (8.6-10.1).
- The worst roof residuals are gutter cells (model 31.3) where the 1 m max-surface DSM picks up the parapet or the slope
  next to them. The raw points confirm the gutter at 31.26-31.4 all round.

## Sources

- Pittsburgh Supercomputing Center, "The Mellon Institute Building" (psc.edu/general/mi.html, archived as
  andrew.cmu.edu/user/gcberry/mi-building): column count, size and weight, hollow trapezoid plan, courts, 3 of 8 storeys
  below grade, flat roof with quarry tiles, granite sidewalk, platform and steps.
- Wikipedia, "Mellon Institute of Industrial Research": architect, dedication, Parthenon proportions.
- SAH Archipedia "Carnegie Mellon Research Institute" (PA-01-AL37): Janssen & Cocken 1931-37, nine storeys with three below
  ground (PSC says eight storeys; the massing does not depend on which).
- USGS 3DEP PA_17County_D24 lidar (2024), tile 17TNE588477, from ref.json.
- Google Maps 3D obliques at 8 headings plus top-down, and Street View on Fifth Ave (Mar 2024), Bellefield Ave (Dec 2024),
  Dithridge St (Nov 2024) and the south alley (Apr 2024). Reference only.

## Uncertainties

- Loggia depth was measured on the N face only; the counts of columns per face are unconfirmed.
- The ducts are white round ducts on supports; they are modelled as solid boxes from the roof up to their top.
- South pads (v 169.2..173.6) at 11.0: they could be raised walks over the areaway or loading platforms. Their tops match
  the lidar; what they really are and their parapets need Street View.
- The W attic face reads up to 0.5 m wider than the symmetric fit around v 205.
- The Fifth Ave grand stair below the platform and the Bellefield sidewalk doors are not in the massing.

## Facades (pass 2)

Script: `src/facades.py` (re-runnable; re-execs massing.py without saving, rebuilds every other child collection, box
UVs, saves). 31,952 triangles, 114 objects, 13 materials. SHADOW 864/3000, COLLIDER 15,091/16,000 (the 62 columns
are most of it). Lidar check unchanged: iou_lidar_tolerant 0.9827, roof median 0.115, p95 0.99, bias -0.111,
lidar_only 104, model_only 14 (the same platform threshold artifact as in pass 1).

**Loggia opened.** M_Base is replaced in the massing by four bands: M_Base_Lo (podium and stylobate to the 12.78 loggia
floor), M_Base_Loggia (the window wall 3.9 m behind the cornice line between the corner piers, 12.78-24.2),
M_Base_Frieze (architrave and frieze 0.55 m behind the cornice line, 24.2-27.0, so its underside is the loggia ceiling)
and M_Base_Corona (27.0-28.2, red roof on top). The top-down outline is unchanged.

**Columns (Street View).** Fifth Ave Dec 2024 frontal pano: **16 columns**, centre bay is the door, a clear
intercolumniation between each corner pier and the first column. South alley Mar 2024 (user pano): **12 columns**. The
PSC total of 62 then gives **17 on Bellefield and 17 on Dithridge** (the Bellefield obliques agree with 17, but the far
ends could not be counted exactly). Spacing 4.1 m on Fifth Ave and 4.0 m elsewhere (from the frontal pano). Pier front
widths follow: N 3.41, W/E 2.51, S 2.14 m. One shared mesh `F_IonicColumn` (unfluted, 16-sided, Attic base on a 2.3 m
plinth, 1.83 m at the base tapering to 1.53 m, astragal, echinus, volute cushion with 8-sided scrolls, abacus), placed
as linked objects `F_Column_<face><nn>` with the axis 1.35 m behind the cornice line, 12.78 to 24.2.

**Elevations.**
- Loggia ceiling: a stone beam from each column back to the window wall.
- Window wall: one window per intercolumniation in a stone surround, 13.5-22.95, three tiers with bronze spandrels and a
  steel-sash grid. The two middle bays on Bellefield, Dithridge and the alley are wide and fully glazed. This is what
  Street View shows on Bellefield and the alley; Dithridge mirrors Bellefield without being checked.
- Fifth Ave entrance (centre bay): bronze doors to 17.4 and a bronze-gridded glazed screen to 23.1.
- Entablature: architrave fascia lines, a bed mould under the corona, and the corona crown. The attic has a plinth course
  and a coping.
- Stylobate: a granite base course on the platform and a cap.
- Podium: a coping at the platform edge and rustication joints every 0.8 m down to the street on every platform face
  and on the south wall.
- South alley: three open dock bays (offsets -17.5, -3.1 and +12.6 m from the face centre; 4.8, 5.6 and 6.1 m wide;
  4.4 m high) with stone lintels.
- Bellefield sidewalk entrance at v 215.6-224.4: two grey steel double doors and a glazed door in bronze between them,
  with stone lintels.
- Fifth Ave grand stair: 8 granite risers of 0.19 m and 0.40 m treads, u UC±27, from the 10.95 terrace down to the
  sidewalk. Its lower steps sink into the rising grade at the east end.

**Courts.** 1,390 triangles of flat window glass, a 1.2 x 2.3 window every ~2.4 m on 8 floors. They are on every
court-facing wall (outer court walls, spine, end walls) and are left out where the connecting wings or the NW infill
cover the wall.

**Signs.**
- SIGN_1 "MELLON INSTITUTE": a limestone panel on the Fifth Ave architrave over the entrance, 9.2 m wide. The words are
  carved in the stone. It would want `font: roman, effect: carved` in data/signs.json, which is a shared file, so that
  is left to integration.
- SIGN_2 "Mellon Institute": the dark sign panel beside the Bellefield doors. The wording is assumed from the building
  name; the panel was not legible.

**Eye-level checks** (renders/facades/, WORKBENCH, eye 1.6 m above the DEM, cameras at the pano positions):
- n_front (Fifth Ave pano): column count, piers, steps and entablature proportions match.
- nw_corner (Fifth and Bellefield): the chamfered corner pier and the podium match.
- w_mid (Bellefield doors pano): glazed centre bays and doors match.
- s_alley (alley user pano): 12 columns, glazed middle bays and the dock bays match.
- sw_bellefield (Bellefield at the alley): the tall rusticated podium and the corner pier match.

**Uncertainties.**
- The W/E column count (17) is inferred from the total of 62.
- The Dithridge face and its podium doors were not checked.
- The window pattern on the non-glazed bays is simplified: the real loggia wall is darker stone with narrower openings.
- The ducts are still boxes.
- There is no rooftop railing.
- Columns are not in the shadow proxy (it uses the massing).
