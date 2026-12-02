# Facilities Management Services Building (`fms_building`, OSM way/27590940): massing notes for the facade pass

CMU's Facilities Management Services (FMS) building is at 233 Hamerschlag Drive (CMU map code FM). It sits on the
slope that falls west from the Newell-Simon / Wean level to Hamerschlag Dr, the road down to Junction Hollow. Scott Hall
is to the south, the CIC (CyLab) to the north and Newell-Simon Hall to the east. OSM tags it `building:levels=3`.

- A web search summary of SAH Archipedia (PA-01-AL43) says the building was added in **1987** as the "Physical Plant
  Building" on the slope behind Hamerschlag Hall. I have not read that page, so check it before it goes in the
  manifest.
- I found no architect, floor area or drawings.

The geometry is the 2024 USGS 3DEP lidar only. The look comes from a Google Maps 3D survey: top-down plus obliques from
headings 0/45/90/135/180/225/270/315 and one close 100-deg view, all in one render-lock burst. That imagery is reference
only; nothing was saved or traced. Scott Hall and the CIC hide much of the building from the N, S and SW obliques. The
W (heading 90-100) and NW (135) views are the useful ones.

Sources for the manifest `sources`:

- https://www.cmu.edu/assets/pdfs/cmu-master-building-list-2019.pdf (233 Hamerschlag Drive, code FM)
- https://sah-archipedia.org/buildings/PA-01-AL43 (CMU campus entry; 1987 Physical Plant / FMS building, unread)
- https://www.usgs.gov/3d-elevation-program (lidar)

## Helpers in `src/`

Run them from `pipeline/` with `uv run python ../blender/reference/fms_building/src/<x>.py`.

- `probe.py img|grid|dem|uv|uvmed`:
  - `img`: heightmap PNG.
  - `grid` / `dem`: max-z and DEM grids in world coordinates.
  - `uv TH u0 u1 v0 v1 step`: max-z grid in the rotated frame. `uvmed` gives the median instead.
- `fit.py`: plane, level and edge fits on raw points in the G frame. It prints every number used below.
- `massing.py`: builds `FMS_BUILDING_MASSING`. It runs in Blender (headless), can be re-run, and saves the .blend.

## Frame

**G**, TH = -15.5 deg. Every OSM edge is within 1 deg of it.

- u runs ESE, along the south front.
- v runs NNE, along Hamerschlag Dr, the service lane and the walkway.
- `x = u cos TH - v sin TH`, `y = u sin TH + v cos TH`.
- `u = x cos TH + y sin TH`, `v = -x sin TH + y cos TH`.

All objects sit at the identity transform. Z is NAVD88 - 272 m.

OSM is right in outline but loose in detail:

- It merges the service lane, the walkway and the east wing into one polygon.
- It puts the tower's W face 1.5 m east of the lidar.
- It stops the W wall 5 m short of the CIC.

## The site and the plaza roof (important)

The building is cut into the hillside. Its main roof is a public **roof plaza at z -4.45**, level with the service lane
and the CIC forecourt. The lidar classifies that plaza as ground: there are no points on it, and the DSM equals the DEM.

| where | grade z |
|---|---|
| Hamerschlag Dr along the W face and the tower base | -14.3..-13.5 |
| roof plaza (= M_Main roof), service lane E of the shop | -4.45..-4.5 (rises to -3.3 toward the CIC N of v -177) |
| service yard S of the shop and the tower (Scott Hall side) | -12.6..-11 |
| E side of the east wing (toward Newell-Simon) | -5.2..-4.8 |
| lane W of the east wing (raised road on a retaining wall; its W parapet tops at -3.3, u -21.5..-20.5) | -4.5 |

M_Main's top is -4.40, 5-10 cm above the DEM. In the sim the terrain is built from the same DEM, so the plaza paving
and the terrain could z-fight. Keep the plaza surface 5 cm or more above grade (or flush and let the terrain show), and
check it in-app.

## Plan and heights (all lidar)

| object | what | plan (G u x v) | roof z | notes |
|---|---|---|---|---|
| `M_Main` | body under the roof plaza | W wall u -55.0 from v -194.75 to -168.8 (the plaza parapet continues to the CIC; OSM stops at -173.9). N side follows OSM (-46.3,-168.8)→(-46.3,-173.9)→(-46.4,-183.8)→(-25.5,-180.2) (buried). E wall u -22.0 (lane), S v -194.75 | -4.40 (paving) | 2 storeys exposed on the W face (street -14 to plaza -4.4 = 9.6 m) |
| `M_ParapetW` | plaza parapet on the W wall | u -55.0..-54.0, v -194.75..-168.8 | -3.40 | 1.0 m over the plaza; 10.6 m over the street |
| `M_Tower` | SW tower that carries the cooling tower | u -60.45..-45.3 x v -207.5..-194.75, all four corners chamfered 1.5 m | deck 2.20 | rises from the street (-14) and the yard (-12.6): about 16 m of tall masonry |
| `M_TowerScreen` | 0.8 m screen / parapet ring around the deck | same outline | 5.30 | in imagery, an open or louvred enclosure band over a solid band |
| `M_CoolingUnit` | cooling-tower unit with 4 fans (2 x 2 in imagery) | u -58.8..-47.6 x v -205.9..-198.0 | 8.00 | unit deck 7.4, fan rims 8.3-8.6 |
| `M_CoolerNW` | free-standing 2-fan cooling unit on a pad by the NW corner, on the street | u -64.6..-56.3 x v -181.2..-175.0, corners chamfered 1.2 | -5.90 | about 8 m above the street; not in OSM (lidar + imagery). A pipe stack at u -59..-57, v -181 reaches -3.9 |
| `M_ShopS` + `M_ShopN` | high-bay shop, green standing-seam roof | u -45.3..-22.0 (W end against the tower) x v -210.65..-194.55. NE corner clipped: E wall u -26.7 down to v -198.3, then a diagonal to (u -22.0, v -203.5), then u -22.0 | asymmetric gable along u: ridge v -196.4 z 0.82; N eave v -194.55 z 0.0; S eave v -210.65 z -6.29 | S slope = plane z = 98.846 + 0.4991 v (26.5 deg, med abs r 0.014). S wall to the yard is about 6 m (yard -12.6 to eave -6.3). N wall rises about 4.4 m above the plaza |
| `M_EastWing` | long green-roofed wing on the lane | u -13.9..-3.4 x v -229.0..-182.3 | gable along v: ridge u -8.64 z 4.12; slope 0.53 (27.9 deg); eaves 1.33 | W slope fit z = 8.095 + 0.5277 u (med abs r 0.04) |
| `M_EastAisle` | E aisle under the continued E slope | u -3.4..1.1 x v -222.5..-182.3, plus a bay to u 2.6 at v -201.0..-193.5 | same plane, eave -1.04 (-1.84 at the bay) | E wall only 3-4 m above the E grade |
| `M_EastCross` | cross gable over the S part of the wing | v -220.0..-209.2 x u -13.9..3.2 | ridge along u at v -214.6 z 4.12; slope 0.5; eaves 1.42 | its E gable end sticks out 2 m past the aisle (u 1.1→3.2). Lidar there is 0.5-0.7 m higher (4.7), so it has a raised pediment / parapet gable end |
| `M_PorchSE` | low porch roof in the SE corner | u -3.4..1.0 x v -225.0..-222.5 | 0.2 falling to -0.75 to the S | a landing / steps at z -2.3, u 2..6, v -225..-222 (outside OSM, not modelled) |
| `M_Loggia` | flat roof-walk along the wing's W side, over the lane | u -18.35..-13.9 x v -229.0..-182.3 | -0.19 (deck) | 4.3 m above the lane. In imagery, a light concrete walk with a balustrade, between the plaza / shop and the wing |
| `M_LoggiaN` | N stub of the walk toward the CIC | u -18.35..-15.0 x v -182.3..-176.0 | 1.06 | |
| `M_StairN` | small gabled head house / gateway at the N end | u -15.0..-13.0 x v -182.3..-176.0 | gable along u, ridge v -178.0 z 4.55 | in the 100-deg oblique, a white pediment at the N end of the walk |

15 objects, 316 triangles, all closed and opaque, so they also serve as the shadow source (SHADOW 312 tris). The volumes
overlap; the building is their union. Bottoms are the DEM minimum around each piece, minus 1 m.

## Elevations, materials and openings (Google 3D, coarse)

Overall palette: tan / buff masonry or stucco walls, light concrete copings and walks, and green standing-seam metal
roofs (the same green as Newell-Simon). Materials are already named `MAT_BuffBrick`, `MAT_CopperRoof`, `MAT_Paving`,
`MAT_Concrete` and `MAT_MetalPanel`, to share with Newell-Simon / Ansys.

- **Tower (SW corner, on Hamerschlag Dr):**
  - buff masonry with chamfered corners
  - a tall **arched window** high on the W face (about 2 storeys tall, mullioned)
  - a horizontal band where the screen enclosure starts
  - a low **curved wall / planter** around its W foot at street level
  - on top, the screened cooling tower (4 big fans, grey metal)
- **W face of M_Main (Hamerschlag Dr, v -194.75..-168.8):**
  - 2 storeys of buff wall under the plaza parapet
  - a large dark opening (loading dock / garage door) toward the N end, under the plaza edge (NW 135-deg oblique)
  - the NW cooler stands about 2 m off this wall
  - window rhythm not readable at this zoom; use Street View
- **S face (service yard, Scott Hall side):**
  - shop S wall: about 6 m, under the low eave of the green roof
  - tower S face
  - the yard has small sheds (outside the model, v -212..-226, z -10..-8)
- **Roof plaza (top of M_Main):**
  - brown / white checker pavers
  - raised planters with trees and shrubs, mostly in the N half (lidar median 1-3 m at u -40..-26, v -170..-187)
  - a big tree at u -34..-26, v -177..-187 (z to 6)
  - picnic tables / benches
  - trees belong to the tree layer; planters can be facade detail
  - the plaza meets the CIC forecourt to the N; the shop's N wall closes it to the S
- **Shop roof:**
  - green standing seam
  - a lidar dropout band at u -37..-26, v -207.5..-204.5 (no returns) is probably a **skylight strip** or recessed glazing
- **East wing:**
  - buff walls, green standing-seam roof
  - N gable end (v -182.3) has a large **arched / fanlight window**
  - the cross gable has pediment ends with a lunette / arched window (the E end faces Newell-Simon; the W end sits over
    the walk)
  - W facade toward the walk: ground-floor windows in a regular bay rhythm and a door under the central pediment
    (100-deg oblique)
  - the walk / loggia deck has a balustrade. Lidar shows 1.0 m-high solid runs at u -18.5..-17.5 (v -191..-202 and
    -209..-219) and a few at u -16.5..-15.5: parapet / planters
- **Entrances:**
  - from the plaza / lane level into the shop's N side, and along the walk into the wing (not confirmed)
  - service doors from the S yard into the shop
  - the street-level W dock on Hamerschlag Dr

## Uncertainties

- **Whether the east wing belongs to FMS.** OSM draws it inside the FMS polygon. Its style (green standing seam, buff,
  arched gables) matches Newell-Simon (about 2000) more than a 1987 plant building. I modelled it as OSM says.
- **The N extent of M_Main** under the plaza is unverifiable (lidar sees only the plaza). The W wall and parapet
  clearly run on to the CIC (v -168.8; the CIC's S wall is at about v -168.3), so the W face continues there.
- **The loggia** is modelled as a solid block to the lane. It may be an open arcade at lane level.
- **The shop's interior levels** are unknown. Its N wall sits about 5 m above the plaza, and its S eave about 6 m above
  the yard.
- OSM says 3 levels: probably street, mid and plaza / shop.

## Lidar check (`hero.mjs verify`)

| metric | value | target |
|---|---|---|
| roof_residual_median_abs | 0.140 | ≤ 0.15 ✓ |
| roof_residual_p95_abs | 0.389 | ≤ 1.0 ✓ |
| cells_model_only_beyond_1m | 0 | 0 ✓ |
| iou_lidar_tolerant | 0.762 | ≥ 0.95 gate ✗ (needs `--accept-iou`) |

The IoU miss comes from lidar-only cells (512) within 6 m of the outline that are not this building. I counted them
with my own mask in `src/` (my mask finds 411):

- 265 are trees: multi-return / sparse cells on the plaza, along Hamerschlag Dr and S of the wing.
- 50 are neighbour buildings inside the 6 m ring: Scott Hall's N wings at z 23-28.6, and the CIC.
- 96 are low site solids:
  - the lane's retaining-wall parapet over the S yard
  - CIC forecourt planters and steps N of the outline
  - plaza planters
  - 1 m railings / planters on the walk
  - the yard sheds

The roof plaza itself can never count (DSM = DEM there). Suggested waiver:
`--accept-iou "roof plaza is lidar ground; lidar-only cells are plaza/street trees, Scott Hall and CIC inside the 6 m ring,
and site walls/planters, not FMS"`.

Worst residuals are small items the facade pass can add:

- a 5 m object on the tower deck at u -52..-50.5, v -196..-197 (a fan motor / stack)
- 1 m planters on the walk
- the cooling unit's fan rims (8.3-8.6 against a unit top of 8.0)

## Facades (pass 2, `src/facades.py`)

Run with `blender -b blender/fms_building.blend --python blender/reference/fms_building/src/facades.py`. The script
re-runs `massing.py` in-process (without its save), edits the fresh massing, rebuilds every child collection of
`FMS_BUILDING` except `_MASSING`, adds box UVs (1 unit = 1 m) and saves. Walls are G-aligned planes; each skin is
built in a wall-local frame (a along the wall, w outward, z).

Sources: Street View, Sep 2023, on Hamerschlag Dr W of the building (panos at G u -69.4 v -196.9, u -69.5 v -187.0,
u -69.5 v -166.8), in the service yard (u -35.3 v -212.4), under the lane deck (u -15.5 v -212.3), at the east
drive-through (u 4.45 v -213.8) and on the CIC forecourt. Imagery is reference only.

### What Street View changed in the reading of the site

- **Hamerschlag Dr (the road) runs through the building twice.**
  - On the W face, a segmental-arched road tunnel opens just N of the tower (v -188.2..-180.6, crown -9.0).
  - On the E side, a drive-through marked "Overhead Clearance 13'9"" runs W under the cross gable
    (v -217.4..-211.8, road -9.45, head -5.2).
  - The road continues under the lane and the walk deck, at yard level (about -10), past covered loading docks,
    into the S yard. The DEM dip at u 2..6, v -203..-221 (to -9.4) is that road's E approach.
  - The lane at -4.5 is a deck over it.
- **The walls are tan precast / stucco with horizontal reveals**, not brick. There is a rough stone or split-face
  block base, cast-stone bands, and green gutters, downspouts and eaves. `MAT_BuffBrick` keeps its name (shared
  colour) but reads as tan render.
- **The NW cooler (M_CoolerNW)** is a grey louvred unit on a steel platform. Under it, inside a fenced compound,
  is a teal generator enclosure.
- **The tower** has a tall arched window on its W face (glass block below, clear arched lights above), banded
  upper walls and an open steel screen frame around the cooling tower.

### Massing edits (every run starts from a fresh massing)

- **Inset by D = 0.3 and re-skinned at w = 0** with real reveals: M_Main + M_ParapetW W face, M_Tower W face,
  M_ShopS S face, M_EastCross E gable end, M_EastWing N gable end.
- **Boolean cuts (exact, cavity faces `MAT_Void`):**
  - W road tunnel in M_Main, 3.4 m deep from the face.
  - E drive-through in M_EastCross + M_EastAisle, 5.1 m deep.
  - Both are open at the bottom; the terrain is the road.
- **M_CoolerNW** solid now stops at the platform underside (-10.6). Steel legs and the generator are facade detail.
- **M_TowerScreen** is now `MAT_Louvre` (steel screen). **M_StairN** walls are `MAT_CastStone` (white head house).
- Massing tris 316 → 372. SHADOW is 358 tris.

### Per elevation

**West (Hamerschlag Dr)**

- **M_Main W face, v -194.75..-168.8:**
  - Openings: the arched tunnel (arch spandrels + soffit in the skin); a grey roll-up door
    (v -193.1..-190.1, head -10.4) with its hood; a brown man door (v -194.45..-193.45); and a louvre
    (v -189.7..-188.8).
  - Trim: 1.2 m stone base; a cast-stone band over the arch (-8.95..-8.25); reveal bands at -7.4 and -5.9; a
    cast-stone coping over the 1 m plaza parapet (-3.40); three steel H-piles of the retaining wall at the N end
    (seen from the CIC garage).
- **Tower W face:**
  - Arched window: v -203.3..-198.9, sill -7.0, glass block (`MAT_GlassLight`, joints every 0.55 m) to -2.2, dark
    clear lights above to a semicircular head (spring -0.8, crown 1.4), three light mullions.
  - Bands wrap all 8 tower faces: stone base to grade+1.5, a sill-line ledge, four upper reveals, a deck
    cornice (1.9..2.2).
  - Screen: steel posts at the corners and mid-edges, plus a top rail at 5.3..5.45.
- **NW cooler:** platform frame ring, 6 legs, teal generator box (u -63.4..-57.6, v -180..-176.2, 2.3 m), louvre
  band on the unit. Band offsets are kept at 2-2.5 cm because the unit's N edge is 4 cm from a lidar cell
  centre: a 6 cm rail there produced 1 model-only cell.
- **Wing W face over the roof walk** (only 1.5 m of wall between deck -0.19 and eave 1.33):
  - 10 short windows, 1.5 x 1.0 m, at 3.25 m bays, proud and white-framed.
  - A glass double door under the cross-gable pediment, with a lunette above.
  - Green eave gutter.
- **Roof walk (M_Loggia):** solid 1 m parapets where the lidar has them (v -202..-191, -219..-209); a pipe rail
  elsewhere and on the N stub; a deck-edge coping; a split-face base on its W face.

**South (service yard)**

- Shop S wall, u -45.3..-22.0, eave -6.29:
  - split-face base to -9.0 with a cast-stone cap;
  - one big louvre in the base (u -37.2..-33.0, -11.0..-9.4), matching Street View;
  - two reveal bands (-8.0, -7.0);
  - green gutter and two downspouts.
- No doors were visible on the part of this wall Street View shows.

**East (Newell-Simon side)**

- **Cross gable E end:**
  - The drive-through portal, with a curved canopy: arched fascia -5.75..-4.15 at the ends, -5.2 at mid-span;
    projects 1.6 m. The lidar sees its top at -4.1. Two diagonal struts.
  - `SIGN_1` "Overhead Clearance / 13'9"" (see open items).
  - A 6 x 3 white-framed window over the canopy (v -216.8..-212.4, -2.9..0.7).
  - A pediment lunette (spring 1.75, r 1.45).
  - A split-face base on the piers, bands, and a raised parapet gable 0.6 m over the roof (lidar 4.7 at the E
    end).
- **E aisle wall:** base, band at -3.45, green eave gutters (also on the bay), downspouts. Street View shows no
  openings on the visible part.

**North (CIC forecourt / plaza)**

- **Wing N gable end:**
  - a fanlight (semicircle, u -11.0..-6.28, spring -0.1);
  - two 2 x 2 windows (sill -2.9);
  - a glass double door at grade between them;
  - split-face base and an eave cornice.
- **Shop N wall over the plaza:** two glass double doors (u -41, -31), three windows, a band, a green gutter and
  a base. This is not confirmed in imagery (no Street View on the plaza).
- **Two concrete planters on the plaza** (0.6 m tall). The lidar shows shrubs and trees 1-3 m tall there.
- **Head house (M_StairN):** an arched dark opening on its N face.

**Roofs**

- Standing-seam ribs every 0.6 m, 215 in all, in `_ROOF_DETAIL` (no collision), on:
  - the shop S slope (clipped to the NE diagonal) and N slope;
  - the wing W and E slopes, including the aisle and the bay;
  - the cross gable (only where its roof is above the wing's).
- Ridge caps.
- Skylight strip on the shop S slope (u -37..-26, v -207.5..-204.5, `MAT_SkylightGlass`, light frames).
- Cooling tower: four fan stacks (rims 8.0..8.55, dark fan wells), louvre band, and the 5 m stack on the deck
  (u -51.3, v -196.6, to 7.2), which was the worst residual cell.

### Numbers

| item | value |
|---|---|
| triangles (`hero.mjs stats`) | 4,817 (budget 60k) |
| objects / materials | 49 / 17 |
| SHADOW / COLLIDER | 358 / 4,023 tris, ok |
| roof_residual_median_abs | 0.133 (was 0.140) |
| roof_residual_p95_abs | 0.389 (same) |
| cells_model_only_beyond_1m | 0 (same) |
| iou_lidar_tolerant | 0.7653 (was 0.762; same waiver reason) |

Materials used:

- shared names: `MAT_Glass`, `MAT_GlassLight`, `MAT_SkylightGlass`, `MAT_WhiteSteel`, `MAT_SplitFaceBlock`,
  `MAT_CastStone`, `MAT_Louvre`, `MAT_Void`, `MAT_RailSteel`, `MAT_SteelTeal`, `MAT_DarkBronze`, `MAT_SignPanel`;
- from massing: `MAT_BuffBrick`, `MAT_CopperRoof`, `MAT_Paving`, `MAT_Concrete`, `MAT_MetalPanel`.

### Comparison renders

Comparison renders were made in EEVEE, with the eye 1.6 m over `REF_terrain`, at:

- the two Hamerschlag Dr panos (tunnel, tower);
- the E drive-through, from 8 m back;
- the S yard;
- an NE oblique.

The tower window, tunnel, roll-up door, shop S wall and drive-through read like Street View.

### Open items for review and integrate

- **Terrain in the tunnels.** The DEM under the building is interpolated. In the renders REF_terrain mounds up
  inside the W tunnel and the E drive-through, and in front of the roll-up door, so the openings look partly
  filled. The sim terrain comes from the same DEM. The ground under both openings should be flattened to the
  road (W about -14.0, E about -9.45), or the tunnels will read as blocked at street level. That is a
  ground / landscape fix, outside this lane.
- **SIGN_1 style.** The real sign is dark lettering on the tan wall. The hero default draws light text, so the
  panel is `MAT_SignPanel` (dark). Integrate could add `data/signs.json` style `{colour: "#2a2a2a",
  background: "#cfc3a8"}` and switch the panel to the wall colour.
- **Not seen in imagery, modelled plausibly:**
  - the shop N wall doors and windows;
  - the wing N gable's door and windows (the fanlight is in the 100-deg oblique);
  - the 1.0 m height of the wing W windows;
  - the plaza planters.
- **Through-passage.** The tunnel and the drive-through are recesses (3.4 / 5.1 m deep), not through-passages.
  The real road passes under the plaza, lane and walk at yard level, which the solid massing and the terrain
  cannot carry.
- **The plaza z-fight note above still stands** (M_Main top -4.40 vs DEM -4.45).

## Export lane (pass 4)

The review fixes are listed in REVIEW.md under "Fixes after review".
- **Skylight choice:** the shop-roof skylight was deleted. The satellite shows unbroken standing seam, and the lidar
  dropout band is read as specular metal.
- **Terrain:** the six patches in `src/terrain_patches.json` (also in the manifest `terrainPatchNeeded`) must go into
  `data/terrain_patches.json` at integrate. Without them the openings are filled by the DEM.
- **SAH Archipedia** (PA-01-AL43) returned HTTP 403 and is still unread, so it is not in the manifest `sources`.
- **Still open:**
  - the tower N-face door and window positions are not checked against the pano (±0.5 m);
  - the walk's stair opening is not modelled;
  - the bridge N of the walk (`M_LoggiaBridge`) may belong to the CIC.
