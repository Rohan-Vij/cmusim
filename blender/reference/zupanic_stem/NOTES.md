# Zupancic Family STEM Center (`zupanic_stem`, OSM way/879491687): massing notes for the facade pass

The building is Central Catholic High School's STEM building. It is not part of CMU: it stands on the Central Catholic
campus at S Neville St / Fifth Ave. OSM spells the name "Zupanic"; the architect and builder spell it **Zupancic**.

- Four storeys, 30,000 SF, completed 2016. It holds 12 rooms that are used as classrooms or labs.
- Architect: **Stantec Architecture and Engineering**. Construction manager at risk: **PJ Dick**.
- An elevator in the building connects the lower campus (gym, parking, football field to the S / SE) with the upper
  campus (the Quad and the 1927 main building to the NE). Exterior ramps also link the two levels.

The geometry is the 2024 USGS 3DEP lidar only; the OSM outline is offset (see Frame). The look of the building comes
from a Google Maps 3D survey from 8 headings plus top-down, done inside one render-lock burst. That imagery is
reference only: nothing was saved or traced.

Sources for the manifest `sources`:

- https://pjdick.com/project/central-catholic-high-school-zupancic-family-stem-center (4 storeys, 30,000 SF, 2016,
  Stantec, the elevator that links lower and upper campus)
- https://www.stantec.com/en/projects/united-states-projects/c/central-catholic-high-school-zupancic-stem
- https://www.wesa.fm/post/central-catholic-add-stem-academic-building (announcement: a four-storey STEM-only building)
- https://www.usgs.gov/3d-elevation-program (lidar)

## Helpers in `src/`

Run them from `pipeline/` with `uv run python ../blender/reference/zupanic_stem/src/<x>.py`.

- `probe.py [--th T] box|sec|dsm|med|fp`: plan-box z percentiles, sections, the DSM height map, median-z maps and
  the OSM outline in the rotated frame. `--th 5.5` switches to the annex frame.
- `edges.py [--th T] u|v ...`: outermost raw points per 2 m strip, which give the wall lines.
- `massing.py`: builds `ZUPANIC_STEM_MASSING`. It runs in Blender, can be re-run, and saves the .blend.

## Frame

There are two plan frames:

- **G19**, TH = 19.0 deg. It covers the main block, both towers' S / W walls, and the low wing's south wall. u runs
  ENE, along the south front; v runs NNW, along the long west face on S Neville St.
- **G5**, TH = 5.5 deg. It covers the NE annex: the NE tower's E / N walls, the block north of that tower, and the
  low wing's E / N walls. They follow the older Central Catholic grid of the Brothers' House and the Quad.

Conversions: `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`, and inversely `u = x cos TH + y sin TH`,
`v = -x sin TH + y cos TH`. Z is NAVD88 - 272 m. Every massing object sits at the identity transform.

The OSM outline sits about 1.1 m too far NNW, along +v19. In world terms the lidar is the OSM shifted by about
(+0.36, -1.04). OSM's two W-face bumps, the SE tower piece and the NE wing are all real; only the offset is wrong.

Grade from the DEM, which is interpolated under the building:

| where | grade z |
|---|---|
| lower campus, S face (parking lot / football field side) | -2.8..-1.9 |
| W face (S Neville St, which climbs north) | -2.6 at the S end, -0.6 at mid-length, +1.7 at the N end |
| E face, S of the low wing | -1.7..+0.9 (ramp / steps up to the plaza) |
| E face, plaza in front of the low wing | +2.0 |
| N face | +2.1..+2.9 |
| upper campus, all round the low wing | +2.0..+2.9 |

## Plan and heights (all lidar)

| object | what | plan | roof z | storeys |
|---|---|---|---|---|
| `M_Main` | main block | G19 u -52.45..-38.55 x v 153.5..198.4 (13.9 x 44.9 m) | plane 15.535 + 0.016 (u + 45): about 15.42 on the W side, 15.65 on the E; med abs residual 0.03 | 4 above the lower campus |
| `M_ParapetS/N/W/E` | 1.0 m wide perimeter parapet, light cast-stone coping in imagery | inside the main block's outline | 16.76 | - |
| `M_BayW1`, `M_BayW2` | two shallow projecting bays on the W face, each about 4.2 m wide and 0.7 m deep. Their tops are flat at 15.55, below the parapet, so the parapet line steps down over them in imagery | G19 u -53.15..-52.45, v 166.1..170.3 and v 181.6..185.8 | 15.55 | full height |
| `M_TowerSE` | SE stair / mechanical tower, red brick. It is L-shaped; both east corners are rounded (r ~1.2, in OSM and imagery) | G19 u -43.2..-34.5 x v 155.9..161.0, plus u -40.0..-34.5 x v 153.55..155.9 | 19.72 (flat, no parapet seen) | 4 + a tall top storey |
| `M_RoofUnit` | rooftop mechanical penthouse: a grey metal box with louvres | G19 u -44.3..-40.9 x v 184.7..193.0 | 18.43 | - |
| `M_RTU1..3` | low rooftop units | G19 u -47.35..-44.65 x v 159.0..161.1; u -47.55..-44.65 x v 162.85..165.0; u -48.4..-44.3 x v 188.6..190.9 | 16.35-16.40 | - |
| `M_TowerNE` | NE elevator tower, red brick, mostly blank. A louvre / small window band sits near the top of its W face | S wall v19 182.0, W wall u19 -39.55, E wall u5 -76.65, N wall v5 177.5 (world corners in massing.py output) | 19.72 | full height |
| `M_NorthAnnex` | block N of the NE tower, between it and the main block's NE corner | u19 -39.55 .. u5 -76.65 x v5 177.5..182.3 | 15.72 | 3 above the upper campus |
| `M_LowWing` | one-storey wing on the upper campus with a flat dark roof (main entrance side, on the Quad / plaza) | S wall v19 175.45; E wall u5 -68.75; N wall v5 183.1; W side: the main block's E wall up to v19 178.3, then a diagonal to the NE tower's SE corner (G19 -35.13, 182.0), then the tower / annex E wall | 6.60 | 1 (about 4.3 m over grade 2.0-2.9) |

These volumes overlap; the building is their union. The model has 15 objects and 220 triangles, all closed and
opaque, so they also serve as the shadow source.

### The open triangle between the low wing and the main block

There is a triangle bounded by the main block's E wall (u19 -38.55) from v19 178.3 to 182, the NE tower's S wall,
and the diagonal edge of the low wing. The lidar has no returns there and the DSM reads grade, so it is **not**
modelled. In imagery it looks like a glazed lobby / light-well corner where the low wing meets the main block; the
SE-looking oblique shows a tall mullioned glass wall in that corner. The facade pass should treat it as an inside
corner with glazing on both faces, not as solid.

## Elevations (Google Maps 3D obliques)

The whole building is **red-brown brick**, close to the Brothers' House and Central Catholic red brick. It has a light
cast-stone / precast coping on every parapet and a light band at the base. Glazing is **blue-tinted** with light
(silver / white) frames.

- **South (lower campus, faces the parking lot and football field; G19 v 153.5, u -52.45..-34.5).** The main
  block's south face has two tall vertical window strips. Each strip is a stack of blue glass with light mullions
  that runs through floors 2-4 or so, with brick between and either side. The SE tower's south face, which is flush
  with the main face, carries one tall dark-glass vertical strip. The tower's two **rounded east corners** read
  clearly. A low flat canopy sits at grade at the foot of the S / SE face (lower-campus entrance); the lidar does
  not resolve it.
- **East (G19 u -38.55, v 161..178).** Between the SE tower and the low wing / NE tower the main block's east face
  is a **blue glass curtain wall**: a regular grid of blue panes with light mullions, about three storeys tall,
  above the low wing's roof line and running down to the plaza where the low wing stops (v < 175.45). This is the
  most distinctive face. The SE tower's east face is brick with one narrow vertical window strip. A ledge or
  sunshade about 0.5-1 m deep projects from it at z ~13.75 (lidar, G19 u -34.5..-34.0, v 155..159.5); it is not
  in the massing.
- **West (S Neville St; G19 u -52.45, v 153.5..198.4).** Brick, with about eight tall vertical window groups. Most
  are pairs of narrow blue windows with white frames running through floors 2-4. The two projecting bays
  (`M_BayW1/2`) each carry a window group. The bottom storey on the S half is partly hidden behind the S Neville St
  retaining wall / planting, which the lidar sees at u19 -62..-54, z 0.8-2.7.
- **North (upper campus; G19 v 198.4).** Brick, with three tall vertical window groups (pairs) on the main block's
  N face. Lidar sees something low (z ~4.4, about 1.8 m above grade 2.6) just off the NE corner at G19
  u -43.5..-38, v 198.5..199.8, world about (-103.3, 175.1). It may be a canopy over a north door or a planter;
  imagery does not settle it.
- **NE annex.** The NE tower is a tall brick box, mostly blank, with a louvre near the top on the side that faces
  the main roof. The annex N of it is brick. The low wing has a flat dark-grey membrane roof with two small units on
  it (G5 u -76..-75, v 173 and u -73..-71, v 178..179, both about 0.7 m tall). Its S face onto the plaza is a glass
  storefront: the upper-campus entrance.
- **West entrance canopy (lower campus).** A flat canopy at z -0.10 projects about 2-3 m W of the W face, at G19
  u -55.5..-52.45 x v 157..162.5 (world about (-103.5, 133.3)), 2.5 m over grade -2.6. It is left out of the massing
  because the DSM does not count it as structure (dsm - dem < 2.5). Model it as a thin facade detail, not as massing.

### Rooftop

- The membrane is grey to dark grey.
- **Five lab-exhaust stacks** (thin cylinders, about 3 m tall over the roof) stand in a line near G19 u ~-47. Tops
  and positions:
  - u -46.76, v 165.65, top 18.38
  - u -45.69, v 169.26, top 18.37
  - u -46.68, v 174.61, top 18.51
  - u -46.89, v 184.91, top 18.63
  - u -47.11, v 187.13, top 18.48
- `M_RoofUnit` has a short west extension that reaches 18.17 at G19 u -44.8, v 190.0.
- Keep the stacks out of the collider (`cm_collide = 0`) and keep them thin.

## Floors (inferred, not published)

The roof is at 15.5. The lowest grade (S face) is about -2.5, and the upper campus is about +2.0. Four storeys over
about 18 m gives a floor-to-floor of about 4.4 m. A likely set of levels:

- L1 at about -2.3 (lower campus entrance)
- L2 at about +2.0 (upper campus / low wing / plaza level)
- L3 at about +6.4
- L4 at about +10.8
- roof at 15.2-15.6

The low wing (roof 6.6) would then be one storey at L2. Nothing published gives these levels. Take the window
heads and sills from imagery.

## Lidar fit (`hero.mjs verify`)

| metric | value | target |
|---|---|---|
| `iou_lidar_tolerant` | 0.9845 | >= 0.97 |
| `roof_residual_median_abs` | 0.020 m | <= 0.15 |
| `roof_residual_p95_abs` | 0.295 m | <= 1.0 |
| `cells_model_only_beyond_1m` | 0 | 0 |
| `iou_osm` | 0.89 | lower because of the 1.1 m OSM offset |

There are 16 lidar-only cells. They come from:

- the planting / retaining wall along S Neville St
- trees and shrubs E of the low wing (z 4-6.7, G19 u -27..-20) and SE of the SE tower
- DSM smear of the SE tower's east-face ledge

The largest roof residuals are the stacks and the small rooftop units.

## Uncertainties

- What the open triangle is: a glazed lobby corner or a light well. It is not solid at roof level either way.
- The floor levels, which are inferred.
- The exact window counts per face. The obliques are only moderately sharp, so check them against Street View along
  S Neville St and in the lower-campus parking lot before modelling them.
- The south-face canopy and the north-side z 4.4 object.

## Facades (pass 2, `src/facades.py`)

Run with `blender -b blender/zupanic_stem.blend --python blender/reference/zupanic_stem/src/facades.py`. The script
re-runs `massing.py` in-process (without its save), rebuilds every child collection of `ZUPANIC_STEM` except
`_MASSING`, adds box UVs (1 unit = 1 m), runs the lidar check and saves. `massing.py` now uses the shared materials
`MAT_BrickRed` (as Alumni Hall / Morewood E-Tower), `MAT_CastStone` (coping) and `MAT_RoofMembraneDark`.

Imagery (reference only; nothing saved or traced):

- Street View on S Neville St, Mar 2025: head-on at the W face (pano G19 u -66.3, v 171.8), from the SW corner
  (heading 40), and from the S end looking N (heading 341).
- Street View in the north lot, Nov 2020: pano G19 u -45.8, v 211.9, heading 150.
- Google 3D obliques from W, N, E (two), SE, and top-down.

### Massing edits

The roof outline and tops are unchanged.

- `M_Main`'s W, S and N walls are pushed in by D = 0.35 m. The E wall stays on the lidar line, because the curtain
  wall there is flush.
- `M_BayW1` and `M_BayW2` are pushed in by D on the front and on both returns.
- A brick skin with real openings sits on the lidar line, from below grade up to z 15.0, the parapet bottom. The
  parapets close the cavity on top, and the bays get a cast-stone cap at 15.55.
- In the punched openings the glass sits 0.20 m behind the skin. Reveals are cast stone, and each opening has a
  flush 0.12 m cast-stone surround and a cast-stone sill.

### Window groups

All four faces use the same tall 2-lite groups, in white frames, at the same absolute heights:

- sill 3.0, head 14.5
- bands from the sill up: clear 3.0-5.4 | blue 5.4-8.0 | clear 8.0-9.9 | blue 9.9-12.4 | clear 12.4-14.5
- extra transoms at 3.45, 8.95 and 14.0

The blue panels are opaque, `MAT_SpandrelGlassBlue`. The clear lites are `MAT_GlassLight`.

### By face

**West (S Neville St).** 9 groups, 2.7 m wide, 3 per section:

- S section: v 153.5-166.1
- middle section: v 170.3-181.6
- N section: v 185.8-198.4

Each bay front has a narrow strip window (0.8 m, z 8.4-14.5) over a small window (3.8-5.4). Each bay return has a
dark glass slit, 0.34 m wide, from 3.0 to 14.5. The slit is visible from the SW in Street View.

- A cast-stone belt course runs at 1.2-1.5.
- L1 (S section only):
  - a white service door at v 154.6-156.4 (Street View)
  - a double door under the lidar canopy (v 158.9-160.7)
  - a 2-lite window at v 164.0
  - a louvre under the south bay
- The lower-campus canopy follows the lidar: u -55.3..-52.45 x v 157.0-162.5, top -0.10.
- Lettering, as `SIGN_1` / `SIGN_2` panels on the parapet face:
  - "Rudolph F. Zupancic '50" over the south bay, z 15.82-16.40
  - "Science / Technology / Engineering / Math" over the S-most group, z 14.80-16.50

**South (lower campus).**

- 2 groups at u -48.7 and -42.8.
- L1: windows at u -48.7 and -45.3, and a glass entrance at u -43.2..-41.4.
- The SE tower's south face has a light-glass curtain strip (u -39.45..-36.25, z 3.0-15.0, 3 columns, transoms
  every 1.5 m) in a projecting cast-stone frame, with glass doors at grade below it.
- A white canopy (z 0.95-1.45) runs from u -45.8 to past the tower corner. It is **held to 1.3 m deep**:
  - Street View shows it about 2.4 m deep.
  - The 2024 DSM reads grade under it, and there are no lidar points.
  - At 2.4 m it produced 8 model-only cells. The same compromise was made for the Tepper and Wean canopies.

**SE tower, east face.** A large cast-stone **cross**:

- bar 0.5 m wide, z 1.6-16.8
- arm 4.5 m wide, z 13.45-14.05, 0.5 m deep

The arm is the "ledge" the lidar sees at z 13.75 (u -34.5..-34.0, v 155-159.5). The 3D obliques from the E and SE
show the cross.

**North (upper-campus lot).** 3 groups at u -40.4, -44.6 and -48.8.

- The east group has a glass door at a landing at z 4.4, which is the lidar object at G19 u -43.5..-38,
  v 198.5-199.8.
- Above the door the bands continue from 6.7.
- A concrete flight of 10 steps rises from the east (u -36.1 to -39.1, v 198.4-200.0) to the landing
  (u -41.7..-39.1), with steel rails. This matches Street View from the lot.

**East.**

- The main block's E face between the towers (v 161-182) is a flush blue curtain wall:
  - 4 glass bays of 3 columns each, between 0.22 m brick piers
  - `MAT_GlassBlue` vision glass, blue spandrels at 5.8-7.0 and 10.2-11.4, transoms at grade + 2.6, 9.9 and 13.6
  - head 14.5
  - a pair of plaza doors in bay 2
- The NE tower has a tall glass slit on its S face (u -38.05..-37.25, z 2.3-18.6) over the open lobby corner, and a
  louvre high on its W face.
- The one-storey wing has a glass storefront onto the plaza (doors at the middle) and on the diagonal face of the
  open lobby corner. Its head band is at 5.6-5.95.
- The wing's north face has a glass door with a metal canopy (N Street View).

**Copings.** Cast-stone lips on:

- every main parapet (16.76)
- the NE tower (19.72)
- the annex (15.72)
- the low wing (6.60)

**Roofs.**

- Louvre bands on the penthouse's long faces.
- Fan plates on the three RTUs.
- Two small units on the low wing.
- The five lab-exhaust stacks as 8-sided cylinders with caps, `cm_collide = 0`.

**Non-colliding detail.** Frames, mullions, surrounds, rails and lips are in `ZUPANIC_STEM_WINDOW_DETAIL`, which
carries `cm_collide = 0`.

### Checks

| check | result |
|---|---|
| `hero.mjs verify` | ok, no gate or target misses |
| `iou_lidar_tolerant` | 0.9896 (massing 0.9845) |
| roof residual median / p95 | 0.020 / 0.21 m |
| `cells_model_only_beyond_1m` | 0 |
| `cells_lidar_only_beyond_1m` | 11 (was 16; the cross and the W canopy took some) |
| `hero.mjs stats` | ok: 4,584 triangles, 63 objects, 13 materials |
| shadow proxy | 220 triangles |
| collider | 3,037 triangles |

EEVEE comparison renders were made at the four Street View panos (eye 1.6 m over `REF_terrain`), plus an SE oblique
and a plaza view.

### Open items for review and integrate

- `data/signs.json` is a shared file and was not edited. Wording is in the glb extras. Suggested style: light metal
  letters on brick, `{ "font": "sans", "colour": "#e6e6e2", "background": "none", "align": "left" }`.
- The south canopy's real depth (imagery about 2.4 m against the lidar's none), and whether the west "canopy" is a
  canopy or a covered enclosure. Both are modelled as canopies.
- The low wing's east face (towards the Brothers' House) was not seen clearly. It is plain brick with a coping.
- The top-down view suggests the NE tower's SE corner is rounded like the SE tower's corners. The massing keeps it
  square.
- Floor levels are still inferred. The north door at z 4.4 does not fit the 4.4 m level scheme and may be a stair
  landing.
