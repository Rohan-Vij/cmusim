# Rand Building: notes for the facade pass

OSM way/44150736, slug `rand_building`, collection `RAND_BUILDING`. **Not CMU (cmu:false)**: CMU's SEI only
leases space here. OSM tags: name "Rand Building", building=office, building:levels=6, office=research,
operator "University of Pittsburgh", addr 4570 Fifth Avenue, Pittsburgh PA 15213.

## Identity and sources
- Google Maps lists "Rand Building, 4570 Fifth Ave" and a "RAND Corporation" pin on this exact plan, at the SW corner
  of Fifth Ave and S Craig St. St Paul Cathedral is across Fifth to the NW, PNC Bank across Craig to the E, Henry St
  to the S, and the Software Engineering Institute (4500 Fifth) east wing ~6 m to the W.
- Class-A office building **completed 2006**. Developer: Elmhurst Group. Anchor tenant: RAND Corporation, which took the top
  three floors. ~110,000 sf. Marketing describes a "modern glass-and-concrete exterior" with underground parking.
  The architect was not found.
- Sources for the manifest:
  https://www.cbre.com/properties/properties-for-lease/office/details/US-SMPL-218151/rand-building-4570-fifth-avenue-pittsburgh-pa-15213 ,
  https://www.globest.com/2003/12/01/elmhurst-group-lands-anchor-for-110000-sf-office-project
  (Google imagery is reference only.)

## Frames
- Plan frame TH = 5.23 deg CCW from east: `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`.
  +u = ENE (toward S Craig St), +v = NNW (toward Fifth Ave). **North (+v) = Fifth Ave, east (+u) = S Craig St,
  south (-v) = Henry St, west (-u) = gap to SEI.**
- The Fifth Ave wall is skewed a further 4.44 deg in this frame: `v = 0.0776 u + b`.
- All numbers are (u, v) in metres; z is Blender Z (NAVD88 - 272). `src/_plan.json` holds every massing polygon in (u, v).

## Massing (`src/massing.py`, re-runnable)
| Object | What | Plan | z |
|---|---|---|---|
| `M_Lower` | floors G-5, lower outline incl. the NE drum | see outline | base 6.35 → 29.93 (ledge / setback terrace) |
| `M_Top` | 6th floor, set back 0.85-0.95 m on the N and E faces, drum full height | see outline | 29.90 → 33.81 (roof) |
| `M_Parapet_SW` | 0.30 m coping strip on the W and S walls | W wall + S wall | 33.58 → 34.11 |
| `M_Parapet_NW` | 0.30 m coping on the two NW step walls | NW steps | 33.58 → 34.11 |
| `M_DrumCrown` | 0.35 m fascia band on the drum's roof edge | arc | 33.58 → 34.38 |
| `M_PH_Screen` | open-top mechanical screen enclosure, 0.35 m walls | u -311.35..-302.20, v 201.15..209.35 | → 39.58 |
| `M_PH_Unit` | unit/box inside the screen | u -308.80..-304.25, v 203.40..207.12 | → 39.33 |
| `M_PH_MachineRoom` | solid machine room east of the screen | u -302.30..-292.76, v 200.60..209.35 | → 37.38 |
| `M_RTU_1..6, 4a/4b` | rooftop units | see `PH_BOXES` in massing.py | 34.86-35.65 |

Outline (each wall is its own robust lidar fit; slice spread ≤ 0.15 m):
- **South wall** (Henry St) v 183.55, u -329.45 .. -288.60.
- **SE corner** steps in twice: E wall u -288.60 for v 183.55..186.00, then u -286.20 for v 186.00..192.60, then
  the main E wall. Imagery shows this as a **glazed stepped corner** (dark glass full height).
- **East wall** (S Craig St): floors G-5 at u **-283.70** (wall points -283.6..-283.8, z 10-30), 6th floor at u **-284.50**
  (roof edge). The 0.8 m set-back starts at v 192.60 and runs north to the drum.
- **NE drum** (Fifth & Craig): quarter circle **r = 10.0 m, centre (-293.70, 217.69)**. It is tangent to the lower N face at
  (-293.70, 227.69) and to the lower E face at (-283.70, 217.69). It was fit to 411 wall points from z 12-31 (median |d| 0.16 m).
  It runs full height to the roof with no setback (roof/parapet points reach the arc), and its crown fascia is at 34.35.
  Imagery: **dark glass curtain wall with a horizontal band at every floor**.
- **North wall** (Fifth Ave): floors G-5 at `v = 0.0776 u + 250.51` (wall points d = +0.9..+1.0 at every z 10-28),
  6th floor at `v = 0.0776 u + 249.66`. The setback runs from the drum (u -293.70) west to u -320.80.
- **NW corner** steps in twice, flush full height: a wall at u -320.80 from v 225.62 (lower) / 224.77 (top) down to v 222.90,
  then v 222.90 west to u -324.25, then u -324.25 down to v 218.50, then v 218.50 west to the W wall. Imagery shows glass bays here.
- **West wall** u -329.45, v 183.55..218.50 (flush full height: wall points at z 18 at -329.25).

## Heights and floors
- Grade (DEM): Fifth Ave side ~8.3 (NE) to ~8.9 (NW); S Craig St falls from ~7.8 at Fifth to ~7.1 at Henry; Henry St
  ~7.2 (SE) to ~8.6 (SW); W gap ~8.4-8.9. The massing base is one plane at 6.35. Start the facade walls at local grade.
- Horizontal returns on the N face sit at **14.0, 18.0, 22.0, 26.0 and 29.9**. These are floor-line bands or sills that
  stand slightly proud: 0.3-0.97 m beyond the roof-edge line, within the lower face.
  Floors: **G 8.3→14.0 (tall lobby, ~5.7 m), 2: 14.0→18.0, 3: 18.0→22.0, 4: 22.0→26.0, 5: 26.0→29.9, 6: 29.9→33.8**
  (6 levels, matching OSM). Roof membrane 33.78; S/W coping 34.08; N/E roof edge ~33.85, so there is no real parapet there.
- The setback ledge at 29.9 on N and E is the top of the floors G-5 precast face. The 6th floor above it is the recessed band.

## Materials and elevations (Google Maps 3D obliques, 8 headings, Dec 2026)
- **N (Fifth Ave) and E (S Craig St) faces, floors G-5:** light cream/beige precast panels with a regular grid of punched
  windows, about 6-7 bays per floor on the north precast stretch. Expect ~3.5-4 m bays. Count them on Street View.
- **6th floor:** a continuous dark-glass ribbon window band set behind the ledge, on N and E. A "RAND" sign appears high
  on the N face near the drum. Confirm the wording and position on Street View (`SIGN_1`, text "RAND").
- **NE drum:** dark blue-grey glass curtain wall, horizontal spandrel band at each floor line, full height.
- **S face (Henry St):** the same cream precast with punched windows on every floor, ~12-13 bays, no setback (no wall
  returns found). The SE stepped corner is glazed.
- **W face:** cream precast with punched windows. The NW stepped corner has glass bays facing Fifth.
- **Penthouse:** dark teal-grey metal panels (`MAT_MetalPanelDark`). The screen enclosure is open-topped (roof points
  at 33.7 inside) with a unit in the middle. The machine room is solid with a flat roof. Several grey RTUs sit on the
  dark membrane roof (`MAT_RoofMembraneDark`).
- Materials already on the massing: `MAT_PrecastLight` (new), `MAT_RoofMembraneDark`, `MAT_Concrete`, `MAT_MetalPanelDark`.
  The glass needs `Glass` in its name (e.g. `MAT_GlassDark`, `MAT_SpandrelGlass` for the drum bands).

## Entrances and street level (to confirm on Street View)
- The main entrance is most likely on Fifth Ave or at the drum corner (Fifth & Craig): a glass lobby in the tall ground floor.
  It is not confirmed.
- Underground parking: the Google place photo shows a concrete garage/loading opening with yellow bollards. Its side is
  unknown. Henry St (S) or the W gap are the likely candidates.
- Sidewalk street trees on S Craig St (about 8.5 m spacing, at v 197, 205.5, 214, 223) and on Fifth Ave stand 2-4 m off the
  facades. There is a larger tree at the Henry & Craig corner (u -287.6, v 181-183).

## Lidar verify (massing)
- roof_residual_median_abs **0.07**, p95 **0.14**, bias +0.02. cells_model_only_beyond_1m **0**.
- iou_lidar_tolerant **0.9223**, which is under the 0.95 gate and is waived with `--accept-iou` (reason in verify.json).
  `src/lidar_only.py` re-creates the 168 lidar-only cells exactly:
  - **113** are a separate ~7 m-high structure in the 6 m gap between the Rand W wall and the SEI east wing (u -338..-331,
    v 183..220). Its returns interleave at z 10.8 and 15.0 like a grille or trellis. In the imagery it is a metal grille
    screen at the foot of the gap, probably garage access or ventilation. It is not part of way/44150736 and is not modeled here.
  - 24 are the S Craig St street trees, 15 the Fifth Ave trees/bus stop, and 10 the Henry & Craig corner tree.
  - The other 6 are the west gap structure (4) and two tree cells in front of the drum (2).
  - Without the west structure, IoU-tolerant would be ~0.977.

## Uncertainties
- Bay counts and window sizes are only estimated from obliques. Check them on Street View.
- Main entrance and garage entrance locations.
- Whether the floor-line bands on the drum (and on the precast) project as sunshades. The lidar shows returns up to ~1 m
  beyond the lower face at the floor levels on the north.
- The SE glazed corner. Its lower floors have no wall returns (tree cover), so the steps are taken from the roof edge only.

## Helper scripts (`src/`)
- `lidar_grid.py [cell] [theta] [zlo] [zstep]`: ASCII height grid in (u, v), and writes `_pts.npy`.
- `fit_edges.py [zlo] [zhi]`: per-wall edge percentiles in a z band.
- `lidar_only.py`: re-creates verify's lidar-only/model-only cells, listed in (u, v) with height above ground.

## Facades (PASS 2, `src/facades.py`, re-runnable; it also runs the lidar check and saves)
Street View survey (reference only; nothing saved): Fifth Ave panos AeWb0fZrZf6EIQ3RDOcRbA (Dec 2024, h 140-170),
hPuZZDM8-1X57wi9TdEjWQ (h 200, the NE corner), Yi0cuHRA5r0iESjM194mNw (h 150/190, NW glass); S Craig St
sEQx-8DyojQyXHs4aPFWtA (Sep 2026, h 235/300); Henry St bsnNcrM6up8RYOsW1ENk9g and k_4HxBdPKciz_LMbGfjiJw (Nov 2024,
h 340/355/40) plus a user photosphere at the Henry St W end (Apr 2024).

**Massing change (ground storey opened).** `facades.py` rebuilds `M_Lower` from `_plan.json` as soffit 13.20 → ledge
29.93 and adds `M_Base` (grade → 13.20) whose outline is notched for the NE porch and the Henry St undercroft, plus
`M_Pier_1..5` (0.9 m square piers). Roofs and footprint are unchanged; re-running `massing.py` restores the solid
`M_Lower`, so always run `facades.py` after it.

What the imagery shows and how it is modelled:
- **N (Fifth Ave), floors 2-5:** 9 window columns between the drum and the NW glass, in 3 structural bays (piers every 3
  columns, pitch ~3.02 m). Deep-set two-light windows (centre mullion, transom at 78 %), 2.05 × 2.30 m, sills at floor +0.80,
  dark frames, projecting precast sills. **E (S Craig St):** 8 columns (pitch 3.14 m), same windows.
- **Ground storey N and E:** storefront between precast piers at the bay lines (granite feet), on a dark granite base
  (taller along Craig, where the sidewalk falls to 7.0) with a light frosted-glass panel up to FFL +0.55, glazing
  with mullions at ~1.55 m and a transom, under a heavy precast band 13.20 → 14.55 standing 0.35 m proud
  (raised from 12.40 after the review: the 2.3 m floor-2 windows scale the fascia to ~1.5 m).
  Citizens Bank occupies the Fifth Ave storefront; its letters are on the band over the W bay (`SIGN_1` "Citizens").
- **6th floor (set back on N and E):** a continuous dark glass ribbon 30.40 → 33.35 with mullions at half the window
  pitch, a precast sill band on the 29.9 ledge (concrete cap on the lower skin), and a dark metal roof-edge coping.
  **"RAND" in large raised letters stands on the drum crown**, centred on the drum and facing the Fifth/Craig corner
  (pano hPuZZDM8 h215 p40 and the Google 3D view, found by the review): `SIGN_6`, a 5.6 x 1.2 m panel at z 34.40-35.60 on
  the 45 deg bisector. There is no lettering on the N or E faces.
- **NE drum:** dark glass curtain wall from the porch soffit (light frosted-glass fascia 13.20 → 13.80) to the dark
  crown fascia, with dense horizontal glazing: a slim light floor line (fz-0.15 → fz+0.10, MAT_GlassRail) at every floor,
  slim dark transoms at fz+1.35 / fz+2.70 (3 lights per storey), and a vertical mullion at every 1.12 m segment. Its ground storey is
  the **open entrance porch** (soffit, one octagonal column) with the glazed lobby wall set back on a chord.
- **S (Henry St):** 13 columns (1 W of the undercroft + 4 bays × 3), 5 rows (floors 2-6, no setback). The ground storey is
  an **open undercroft** 5.45 m deep (v 183.55 → 189.0, u −324.8 → the SE step) on piers at u −315.75 / −306.70 /
  −297.65 plus the SE corner and SE step piers. It is open through the SE corner to Craig (the "Pass-Through Lane").
  Bays from W: the garage-ramp bay, a ~1 m precast dado with a steel rail looking down onto the descending ramp (not
  modelled), the dark ramp void above it with the set-back "CLEARANCE 6'4"" beam (`SIGN_5`) at grade + 2.4, and a steel
  service door at the back just W of the pier at u -315.75; the pass-through lane bay with the green "Pass-Through Lane" /
  "Clearance 9' 8"" signs on the fascia (`SIGN_3`, `SIGN_4`); two bays closed at the pier line by 1.2 m granite dado walls. Back wall precast on a granite dado.
- **SE stepped corner:** precast, flush to the roof, 1-2 narrow window columns per step face (the old note's "glazed
  corner" was wrong: Henry St h40 shows punched windows on the step faces).
- **W (gap to SEI):** 11 columns × 5 rows, granite base course, a steel exit door near the S end.
- **NW stepped corner:** full-height dark glass curtain wall (verticals ~1.2 m, slab bands, sill rails, transoms at
  fz+1.8 / +2.9), granite base, metal coping on top; a pair of glass doors at the foot of the Fifth-facing step (second
  entrance), glazed down to the granite landing (the base course is cut at the doors).
- **Roof:** copings on S/W (precast) and the NW steps (metal); screen-enclosure louvre slats, a machine-room door and
  louvre, a roof hatch and five vent caps.
- Materials (8, all shared names): MAT_PrecastLight, MAT_GlassDark, MAT_MullionDark, MAT_Granite, MAT_GlassRail (the
  frosted base panels and porch rails), MAT_MetalPanelDark, MAT_Concrete, MAT_RoofMembraneDark.
- Signs: SIGN_1 "Citizens", SIGN_2 "4570" (on the frosted rail of the granite plinth under the drum, facing Fifth),
  SIGN_3 "Pass-Through Lane", SIGN_4 "Clearance 9' 8"", SIGN_5 "CLEARANCE 6'4"", SIGN_6 "RAND" (raised metal letters on the
  drum crown). Styles for `data/signs.json` at integrate (a shared file, not edited by this lane): SIGN_6 raised metal
  letters (background none, effect raised); SIGN_3/SIGN_4 green panels with white text; SIGN_1 green Citizens lettering.

## Entrances
| Entrance | Faces | (u, v) | local (x, y) | sill |
|---|---|---|---|---|
| Main lobby (2 pairs of glass doors in the lobby glass under the drum) | Fifth & Craig corner porch | (−288.14, 223.21) | (−307.29, 196.02) | 8.85 (porch platform) |
| Fifth Ave flight: 4 risers × 0.167 up to the porch, arc steps at angles 15-32° from the N tangent (a 0.9 m granite plinth with a frosted rail and "4570" fills 0-13.6°) | Fifth Ave sidewalk (8.18) | centre (−293.7, 217.69), r 10.0 → 10.96 | | 8.85 |
| Craig St flight: 7 risers × 0.167, arc steps at angles 60-88° | S Craig St sidewalk (7.68) | r 10.0 → 11.92 | | 8.85 |
| NW glass doors (pair, 1.9 m) | Fifth Ave, at the NW step | (−322.52, 224.40) | (−341.64, 194.07) | 8.94 (granite landing) |
| Garage ramp bay (dado + rail, ramp void, "CLEARANCE 6'4"" beam); not walkable | Henry St, undercroft W bay | (−321.00, 188.0) | (−336.80, 157.96) | grade 8.27 |
| Steel service door, back of the W bay | Henry St undercroft | (−317.00, 188.0) | (−332.82, 158.32) | 8.05 |
| Steel exit door | W gap (SEI side) | (−330.45, 187.55) | (−346.17, 156.65) | 8.59 |
No accessible ramp was confirmed. Each flight has granite cheek walls with frosted rails at both ends and a centre
handrail; frosted glass rails edge the platform between the flights.

## Landscape hand-off
- Undercroft floor (u −324.8 → −286.2, v 183.55 → 189.0): asphalt lane at grade (DEM 8.4 W → 7.2 E), the pass-through
  lane exiting E through the SE corner to S Craig St; a garage ramp descends behind the W bay portal (not modelled).
  Yellow bollards stand at the lane and garage bays on the Henry St sidewalk edge.
- Fifth Ave and S Craig St sidewalks up to the arc steps; street trees in tree pits (S Craig v 197 / 205.5 / 214 / 223;
  Fifth Ave in front of the storefront bays). The Henry & Craig corner tree.
- The black fence/gate closing the W gap to the SEI at the Fifth Ave end, and the ~7 m grille structure inside the gap
  (lidar-only cells, not part of this building).

## Lidar check after facades
roof_residual_median_abs 0.07, p95 0.14, bias +0.02; iou_lidar 0.880; iou_osm 0.956; iou_lidar_tolerant **0.9247**
(up from 0.9223; still waived for the W-gap structure, which now accounts for most of the 163 lidar-only cells);
cells_model_only_beyond_1m **0**. Stats: 10,673 triangles, 100 objects, 8 materials, SHADOW 619/3000,
COLLIDER 7,841/16,000, all ok.
Renders: `renders/facade_{n,ne,craig,henry,nw}.png` (eye 1.6 m over grade at the Street View panos) and
`renders/overview_{ne,sw}.png`.
