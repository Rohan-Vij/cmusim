# Woodlawn Apartments (`woodlawn_apartments`, OSM way/27591503): massing notes

CMU undergraduate housing at 5176 Margaret Morrison St, on the corner with Forbes Ave (about 35 residents).
The Frame, CMU's student-run art gallery, has the Forbes Ave storefront on the first floor. The building is a
three-storey 1920s-style walk-up apartment block in buff brick with a flat roof, a partly sunken basement at
the west end and a light-well notch in the rear wall. Architect and year are not published (CMU Housing calls it
"Woodlawn"). Street View (Nov 2024) labels the Forbes end "5207 Forbes Ave" and the front "5198 Margaret
Morrison St". Use 5176 Margaret Morrison St, the OSM and CMU address.

## Frames and script

- World W: X east, Y north, Z = NAVD88 - 272 m.
- Grid G is rotated +29.1 deg CCW from world: `u = x cos + y sin`, `v = -x sin + y cos` (`x = u cos - v sin`,
  `y = u sin + v cos`). Larger u is ENE, toward Forbes Ave. Larger v is NNW, toward Margaret Morrison St.
  Every OSM edge is axis-aligned in G.
- Faces in this file:
  - **N**: the long front to Margaret Morrison St, facing NNW at 331 deg.
  - **E**: the short end to Forbes Ave, facing ENE at 29 deg.
  - **S**: the long rear to the wooded back yard and 5210 Forbes, facing SSE.
  - **W**: the short end toward Spirit House, facing WSW.
- `src/massing.py` is re-runnable. It rebuilds `WOODLAWN_APARTMENTS_MASSING`, runs the lidar check and saves the
  file. The analysis tools are `src/ugrid.py`, `src/xsec.py`, `src/edges.py`, `src/walls.py`, `src/probe.py` and
  `src/lidar_only.py`, all with TH = 29.1.

## Measured outline (lidar wall-face returns; OSM is ~0.5 m small on every side)

| line | G | notes |
|---|---|---|
| N wall (Margaret Morrison) | v = -563.15 | face p95 -563.17 |
| S wall (rear) | v = -577.00 | face p5 -576.97 |
| E wall (Forbes) | u = 450.75 | face p95 450.68, parapet p95 450.85 |
| W wall | u = 426.55 | face p5 426.58 |
| rear light-well notch | u 438.00..440.80, v -577.00..-574.45 | full height (only threshold returns inside, DEM 17.0) |

The body is 24.20 x 13.85 m. World corners are NW (646.59, -284.62), NE (667.73, -272.85),
SE (674.47, -284.95) and SW (653.32, -296.72). The middle of the rear notch is at (664.55, -290.47).

## Heights

- Ground (DEM) falls toward Forbes. Along the N sidewalk it runs from 16.56 at the W end to 16.01 at Forbes.
  The E (Forbes) side is 15.97-16.27. The rear yard is higher: 18.6 at the SW corner and 16.3 at the SE corner.
  The W side runs from 18.3 (S) to 16.5 (N). The body base is at 15.44 (DEM min - 0.5).
- The roof membrane is the plane `z = 27.153 - 0.0037 (u - 438) + 0.0160 (v + 570)`, with an rms of 0.075. It
  sits at 27.27 at the N parapet and 27.03 at the S one, so it drains to the rear.
- Parapets are 0.35 m thick and rise about 0.55 m above the roof:
  - 27.72 on the N, S and W faces, and 27.66 at the ends of the E face.
  - **N entrance bay** (u 437.45..441.00): raised to 27.95. This is the quoined centre bay with the arched door.
  - **E central panel** (v -573.80..-567.50): raised to 27.87. This is the stepped parapet over the Frame
    storefront, seen in Street View.
- Floor levels are estimated from Street View sill lines, scaled to the 11.3 m wall. Each is about ±0.3 m:
  - The basement is partly below grade at the W end (small windows at sidewalk level, right side of the N face).
  - First-floor FFL is about 18.0 (sills about 19.0).
  - Second-floor FFL is about 21.0 (sills about 22.0).
  - Third-floor FFL is about 23.9 (sills about 24.8).
  - The roof is at 27.15.
  - On Forbes the first floor is the Frame storefront: floor about 16.7 (a few steps up from the 16.1 sidewalk).
    The display windows run from about 17.0 to 19.7, with a dark sign band and cornice up to about 21.2.

## Elevations (for the facade pass)

**N face (Margaret Morrison St, main front).**
- Buff/tan brick laid in running bond. Darker brick soldier/band courses run at the first- and second-floor
  sill lines, and a corbelled band sits under the coping.
- **Central entrance bay** at u ≈ 437.45..441.00 (world mid (657.64, -278.47)):
  - Toothed (quoined) brick edges, flush with the wall (lidar shows no projection over 0.2 m).
  - An arched doorway with a double glass door. "WOODLAWN" is lettered on the arch (Street View). Make it a
    `SIGN_` panel with text `WOODLAWN`.
  - Two wall lanterns flank the door.
  - Above the door are single windows at half-floor levels (the stair hall).
- Window groups per floor, E to W: two pairs, a triple, the bay, a triple, then two pairs. They are double-hung
  with dark frames, and some upper windows have A/C units.
- The first floor at the E end is blank brick behind the gallery, with an FDC and fire-alarm plates near the bay.
- At the W end, basement windows sit at sidewalk level below the first-floor windows.
- A card reader / intercom pedestal stands right of the door.

**E face (Forbes Ave).**
- **First floor: the Frame gallery storefront.** The wall is dark charcoal-painted, with:
  - a central recessed glass door up a few steps, with the sign "THE FRAME" above it (a `SIGN_` panel);
  - two large display windows, each under a small flat dark-metal canopy;
  - a wall lantern either side of each window;
  - an access ramp at the S (left) end;
  - a continuous cornice at about 21.2.
- Above the storefront are two brick floors, each with three window groups (pair, triple, pair) and A/C units.
- The parapet has a raised central panel with small diamond/rectangle brick accents.

**S face (rear).**
- Brick, with the full-height light-well notch at u 438.00..440.80. The notch is 2.55 m deep, and its walls have
  small windows.
- A **red canopy** sits at top-floor head height. It is already modelled as `M_Canopy_S` at u 430.0..436.5,
  projecting 1.75 m, top 27.05 at the wall falling to 26.55. Lidar returns under it at z 19-24 point to a steel
  fire escape or brackets below it.
- The yard is wooded and tree crowns touch this face.

**W face.**
- Brick. A second **red canopy**, `M_Canopy_W` at v -569.70..-566.00, projects 2.05 m with the same section.
  Returns under it suggest another fire escape.
- Trees stand between this face and Spirit House (u 412-422).

**Roof.**
- White/light grey membrane, with light cast-stone or metal coping on the parapets.
- `M_RoofHatch`: a hatch/exhaust box at u 438.95..439.85, v -571.95..-570.65, top 28.22.
- `M_Flue`: a metal flue against the S parapet at u 445.5..446.0, v -576.40..-575.95, top 29.25.
- Several small round vents (0.3-0.5 m, under the lidar resolution) are visible in the top-down view.

## Objects (collection `WOODLAWN_APARTMENTS_MASSING`, 17 objects, 220 tris)

- `M_Body`: brick prism with the notch, with its top on the roof plane (`MAT_BrickBuff` + `MAT_RoofMembraneLight`).
- `M_Parapet_*`: 12 runs (N_W, N_Bay, N_E, E_N, E_Panel, E_S, S_E, S_W, Notch_W/E/N, W), with brick sides and
  `MAT_StoneCoping` tops.
- `M_RoofHatch` and `M_Flue` (`MAT_MetalGrey`).
- `M_Canopy_S` and `M_Canopy_W` (`MAT_CanopyRed`, `cm_collide = 0`).

## Lidar check (hero.mjs verify)

| metric | value |
|---|---|
| roof residual median / p95 | 0.051 / 0.197 m |
| `cells_model_only_beyond_1m` | 0 |
| `iou_lidar_tolerant` | 0.7513 (waived with `--accept-iou`) |

The 145 lidar-only cells were classified from the raw points with `src/lidar_only.py`. None of them is
Woodlawn structure:
- **66 multi-return tree crowns**: 54 in the wooded rear yard, 11 street trees along Margaret Morrison St and 1
  on Forbes.
- **49 low-spread cells**:
  - small rear-yard trees and crown tops 4-8 m up;
  - 2.2-2.5 m cars and dumpsters at the Margaret Morrison curb;
  - a 2.3-2.5 m object outside the NW corner (z 18.8-19.1, u 424.8..426.5, v -566..-563.3), which the Google 3D
    view shows as dumpsters or an enclosure by the curb;
  - two 12-13 m crowns off the NW and NE corners.
- **16 cells** inside the neighbouring building way/544174407, 4 m to the S.
- **14 DSM-only cells** with no class-1 points: Forbes signal poles and wires.

The waiver text is in `hero/verify.json`. Pass the same `--accept-iou` reason again at export.

## Sources and uncertainties

- Sources:
  - USGS 3DEP 2024 lidar (`ref.json`), which sets every dimension above.
  - Google Maps 3D obliques at headings 0/45/90/135/225/315 plus top-down, and Street View (Nov 2024) of the
    Margaret Morrison front and the Forbes storefront. Used as reference only.
  - CMU Housing: Woodlawn Apartments (35 residents). The Frame Gallery (CMU student gallery, 5200 block of Forbes).
- Uncertain:
  - floor levels (±0.3 m);
  - the canopy undersides and anything below them;
  - the notch walls (windows unseen);
  - the W face, which trees hide in every view;
  - the exact brick colour, which varies between buff and tan with lighting.

## Facades (pass 2, `src/facades.py`)

`src/facades.py` is re-runnable. It re-execs `massing.py` (no save), rebuilds every other child collection of
`WOODLAWN_APARTMENTS`, adds box UVs (1 unit = 1 m), runs the lidar check and saves the file. Every wall gets a brick skin
0.12 m proud of its massing wall, with punched openings and glass 0.02 m proud of the massing wall, so the reveals are
0.10 m. The massing stays the shadow and collider source.

### Evidence

All imagery was used as reference only; nothing was saved or traced. Chrome ran inside the render lock and the tab is
closed. Note that the Street View `fov` in Maps URLs is the **vertical** FOV: to match a 1280x580 render, use lens ≈ 8.2.

| Pano (Nov 2024) | Heading | What it shows |
|---|---|---|
| AtymMuF9HpAt6r7VPdL2wA, Margaret Morrison St | 151 | The N face square-on. Groups were measured against the two corners, keystone-corrected per row. Heights come from a two-point camera fit (bay parapet 27.95, sidewalk 16.3). |
| sLbjguoZHVb7KkMMou3rHg, Forbes Ave | 212 | The E face square-on. |
| z1ghJ7Hj0GbOMMCjrzXdTQ, 5210 Forbes | 265 | The S face from the SE: single windows, plus a brick chimney stack on the S parapet (this is the massing `M_Flue`). |
| jPGSciI0afSEwZTorInTBQ and PVshPCwze3nAZKANc02pOg, Margaret Morrison St | 150, 110 | The W face. |

### N face (Margaret Morrison St)

- **Window rows** (sill / head):
  - 1st floor: 19.00 / 20.65
  - 2nd floor: 22.10 / 23.65
  - 3rd floor: 25.00 / 26.40
- **Upper groups, E to W** (u centre):
  - pair 448.98
  - pair 446.15
  - triple 442.48
  - the bay
  - triple 435.88
  - pair 431.65
  - pair 428.40

  Pairs are 1.75 m and triples 2.60 m: black double-hung units with meeting rails and light cast-stone sills.
- **1st floor:** blank brick E of the bay (the gallery is behind it). W of the bay are the triple and two pairs.
- **Basement:** three pairs at sidewalk level at 435.2, 431.6 and 428.2, z 16.75-17.75.
- **A/C units:** on the W pairs and the E triple, as seen in Street View.
- **Entrance bay** (u 437.45-441.00):
  - The bay is flush, with toothed quoins on both edges. Stair-hall singles at half levels, 20.65-22.30 and 23.50-25.20.
  - Arched entrance: a 2.0 m opening with a semicircular head (spring 18.95, apex 19.95) and a brick rowlock ring and jamb surround.
  - A black double glass door from 16.47 (one step over the 16.3 sidewalk), with a glazed tympanum.
  - `SIGN_1` "WOODLAWN APARTMENTS" is the lettering in the tympanum. The middle letters were hidden by the Maps marker.
  - Two black lanterns, and a card-reader pedestal right of the door.
  - `SIGN_2` "Woodlawn / Apartments" is the dark CMU plaque.
  - `SIGN_3` "FDC" is the plate E of the bay.
- **Banding:**
  - quoins at both N corners;
  - a cast-stone belt course at 21.30-21.45, stopping at the bay;
  - a corbelled band at 27.05-27.22 under the coping;
  - stone diamonds in the parapet at u 447.55 and 430.0.

### E face (Forbes Ave): The Frame

- **Storefront:** a charcoal-painted ground floor up to the cornice (20.95-21.45, returning past both corners). It has:
  - a S display window (s 0.4-2.4, 3 lights) and a N display window (s 6.35-12.0, 4 lights), glass 17.10-19.50, each
    under a flat dark canopy (19.56-19.68, 0.65 deep);
  - a projecting portal (pilasters 0.30 deep with stepped caps) around a recessed double glass door, v -573.4..-571.7,
    floor 16.85;
  - `SIGN_4` "THE FRAME" on the portal header;
  - four lanterns;
  - three concrete risers with black handrails down to the 16.15 sidewalk;
  - a ramp along the wall from the S corner up to the landing, with a dark side curb and rail.
- **Upper floors:** a S pair (-575.95, 1.5 m), a triple (-572.55, 2.5 m, over the portal) and a N pair (-566.80,
  1.9 m), each with an A/C unit.
- **Banding:** quoins above the storefront, and a stone diamond in the raised parapet panel.

### S face (rear yard) and light well

- **S face:** single windows (0.9 m) at u 442.9, 447.0 and 449.2 E of the notch, and at 428.2 and 437.25 (0.7 m) on either side of the S bay.
- **Notch side walls:** a small single per floor.
- **Notch back wall:** a solid rear door at grade (16.86), plus stair-hall singles at half levels.
- **Chimney:** the lidar flue is clad as a brick stack with a stone cap (top 29.27).

### W face and the bays

- **W face:** single columns at v -564.6, -570.7 and -574.1. A basement door at -564.6 (grade 16.88) has a small red canopy over it.
- **Enclosed porch bays:** Street View W face shows a three-storey cream-clad projecting bay under the red roof, so
  `M_Canopy_W` is that bay's roof, not a free canopy. The bays (`F_Bay_W`, `F_Bay_S`) have:
  - walls 0.20 m inside each red roof edge;
  - a brick base up to 18.0 (W) / 18.4 (S), then cream cladding (`MAT_Plaster`) up to the roof underside at 26.20;
  - a cast-stone string course at the base of the cladding;
  - a window pair per floor on the outer face, and narrow singles on the sides.

  The S bay under `M_Canopy_S` is **assumed** to match the W one. The rear yard is wooded and no street view reaches it,
  but the lidar returns at 19-24 under the roof support it.
- **Fire escape:** a black steel fire escape on the W face, S of the bay (v -576.3..-571.9, 1.1 m deep). It has:
  - landings at 21.0 and 23.9 with rails;
  - two flights, the lower one reaching the yard at 18.2;
  - `cm_collide = 0` (`FIRE_ESCAPE_DETAIL`).

### Roof

- A stone coping cap over every parapet and its skin, with the raised N bay and E panel sections.
- A metal lip on the hatch.
- Five small round vents (`TRIM_DETAIL`).

### Collections and materials

- **Collections:** `FACADE_N/E/S/W` (skins, storefront, bays), `ROOFS`, `TRIM_DETAIL` (frames, sills, quoins, bands,
  A/C units, lanterns, rails, canopies over the windows; `cm_collide = 0`), `FIRE_ESCAPE_DETAIL` and `SIGNS`.
- **New materials:**
  - `MAT_GlassDark`
  - `MAT_DarkBronze` (black frames and steel)
  - `MAT_PaintCharcoal`
  - `MAT_Plaster` (bay cladding)
  - `MAT_Concrete`
  - `MAT_SignDark`

### Street-level comparison

Renders `renders/fac_{n,e,w,se}.png` were taken from the same pano positions, with the eye 1.6 m above the terrain.

| Face | Result |
|---|---|
| N | The group order, bay, arch, lanterns, plaque, basement row, A/C units, belt, quoins and diamonds all match. |
| E | The storefront layout and the upper pair/triple/pair match. |
| W | The cream bay with its red roof, the fire escape and the basement-door canopy match. |
| S | The chimney and singles match. |

### Lidar check and stats

- **Lidar:** `iou_lidar_tolerant` is 0.7568, up from 0.7513 (waived as before). Roof median / p95 is 0.051 / 0.197 m,
  with 0 model-only cells.
- **Stats:** 6589 triangles, 11 materials. Shadow proxy 220 tris, collider 3620 tris.

### Uncertain

- floor and sill heights (±0.3 m);
- S face window columns (seen only obliquely through trees);
- the S bay (assumed);
- the arch lettering's full wording;
- the S-end ramp geometry (about 1:6; it could be a cellar bulkhead);
- the fire-escape stair layout (simplified).
