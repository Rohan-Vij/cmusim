# 300 S. Craig St. (`craig_300`, OSM way/34262288): massing notes for the facade pass

CMU building, map code **3SC**. It houses CMU Police, offices (CMU Masters of Software Engineering) and rented
ground-floor shops (Google labels: Wushiland Boba, GG's Cafe Express). The south block's Filmore St side has its
own address, **4551 Filmore St**. It is the same building, not a separate one, and has no separate OSM way. It was
renovated and certified LEED Silver in 2007. The building has two joined red-brick blocks of four brick storeys,
each topped with a grey standing-seam metal mansard, a grey corrugated-metal penthouse and two brick stair towers.

## Frame

- Grid G: origin O = (-312.0, 57.0), rotated TH = 5.55 deg. `u` runs east toward S Craig St and `v` runs north
  toward Winthrop St; Filmore St is on the -v side. `G(u, v)` in `src/massing.py` converts to world XY.
- Heights are given as h = Z - 6.40 (the median bare-earth level), so Z = 6.40 + h. Ground around the walls runs from
  Z 6.0 to 6.9 and falls to the south and east. Massing base is Z 5.70 (0.3 m below the lowest DEM cell).
- The OSM outline sits 0.5-1.6 m inside the lidar walls on the N, W and E sides. All walls below come from the lidar.

## Volumes (collection `CRAIG_300_MASSING`, 11 objects, 196 tris)

| Object | Extent (G) | Heights h (Z = 6.40 + h) | Notes |
|---|---|---|---|
| `M_North` | u -24.05..15.6, v 0.40..25.65, plus west strip u -24.05..-17.45, v -5.25..0.40 | brick walls to **13.65**; mansard: steep face to 17.0 at 0.95 m in, shallow upper slope to the **17.65** ridge at 2.45 m in, flat roof **17.10** from 2.9 m in | Mansard on the E (Craig), N and W faces. The S face (v 0.40) has a straight brick wall to the 17.65 coping. The west strip's S face rises straight to 17.0 and then slopes to 17.65 at 1.5 m in |
| `M_South` (4551 Filmore) | u -17.45..22.65, v -23.95..0.50 | brick walls to **13.65**; S + E: steep mansard to a **15.95** ridge at 0.6 m in; W + N: brick parapet to 15.95 (W measured 16.05); roof membrane h = 14.86 + 0.0169 u (14.57 at the W wall, 15.24 at the E) | The roof falls toward the west |
| `M_Penthouse` | u -17.95..6.4, v 0.40..16.75 | top **21.75** (coping 21.9-22.0) | Grey corrugated metal. Its S face is flush with the north block's S wall and rises 7 m sheer above the south block's roof |
| `M_Fan_1`, `M_Fan_2` | u -9.30..-5.95, v 11.80..14.55; u -14.90..-13.05, v 3.60..4.75 | tops 22.28 / 22.20 | Exhaust fan curbs on the penthouse. Fan_1 is the large boxed fan seen in the obliques |
| `M_Tower_E` | u 10.40..17.15, v 7.20..11.05 | brick to 16.90 on the street face; steep metal cap to a flat top **20.40** (rim 20.6) | Brick stair and entrance tower projecting 1.55 m into the S Craig St sidewalk, with a tall narrow vertical window slot up its face |
| `M_Tower_NW` | u -17.90..-10.40, v 21.00..24.95 | top **20.15** (rim 20.5) | Brick stair tower behind the north mansard; its N face is 0.7 m behind the eave line |
| `M_Annex_W` | u -23.65..-17.45, v -8.95..-5.25 | lean-to roof 6.85 at the wall falling to 4.35 at v -8.95 | One-storey lean-to in the west re-entrant corner (parking-lot side) with a grey roof. It may be an open, post-supported shed. The lidar cannot tell |
| `M_RTU_S` | u -4.00..-2.50, v -13.12..-8.68 | top 16.32 | Rooftop unit on the south block |
| `M_Canopy_S`, `M_Canopy_N` | u 15.6..17.40, v 0.90..6.70; u 15.6..17.55, v 15.70..19.90 | 3.80-4.10 / 3.90-4.25 | Metal entrance canopies on S Craig St, one each side of the east tower. They are modelled as solid slabs; the facade pass can replace them with thin canopies and hangers |

Corner coordinates (world XY): NB NW (-338.42, 80.20), NB NE (-298.95, 84.04), junction on Craig (-296.51, 58.91),
SB NE (-289.50, 59.69), SB SE at Craig and Filmore (-287.14, 35.35), SB SW (-327.05, 31.47), west strip SW
(-335.43, 49.45). Tower E street face: (-295.63, 65.82) .. (-296.00, 69.66).

## Elevations (Google 3D obliques and Street View; imagery is reference only)

- **S Craig St (E), north block** (v 0.4..25.65): red brick, ground floor plus three upper floors of punched
  rectangular windows with light cast-stone lintels. The 5th floor sits in the grey standing-seam mansard, with
  round-arched dormers (about 4-5 north of the tower). There are shopfronts at grade: a NE-corner shop with a
  yellow panel (Wushiland Boba, about 304 S Craig) and doors under the two canopies. The east tower (brick, dark
  vertical glazing slot, arched door openings at its base) rises through the mansard to 20.4. Street trees in
  planters stand along the curb.
- **S Craig St (E), south block** (v -23.95..0.5): the same brick and lintel language, four rows of windows, and a
  short steep mansard band (13.65 to 15.95) with no dormers. GG's Cafe Express is at grade.
- **Filmore St (S), "4551 Filmore"**: red brick. The lowest row is small near-grade windows, because ground falls
  toward Craig. Above are three rows of rectangular windows with cast-stone lintels and keystone blocks, in roughly
  9-10 bays across 40 m. The short standing-seam mansard band runs along the top. There are wall-mounted conduits
  and a service door near the Craig end.
- **North (Winthrop side)**: red brick with four rows of rectangular windows. The mansard storey has round-arched
  dormers (about 9 along 39.7 m). The NW stair tower rises above it at the west end. There is a parking lot and an
  alley; a utility line runs along v 27.5.
- **West (parking lot)**: the north block's west wall and the south block's west parapet are **painted** brick in
  light grey or white over a rusticated stone base. It has tall arched windows with blue frames and stone sills
  (user photo, Apr 2024). The lean-to annex sits in the corner.
- Roofs: black membrane on both blocks. The penthouse is grey corrugated metal on all four faces.

Floor heights: four brick storeys in 13.65 m above the base (about 3.4 m each), then the mansard storey from
13.65 to 17.1. These are estimates; measure sills in Street View before placing windows. The south block's floors
probably line up with the north block's floors, but this is not checked.

## Lidar fit (`hero.mjs verify`)

- `roof_residual_median_abs` 0.018 m, `roof_residual_p95_abs` 0.19 m, `roof_bias_median` -0.016 m, 1,181 cells
  compared.
- `iou_lidar_tolerant` **0.9274**, below the 0.95 gate and the 0.97 target. `cells_model_only_beyond_1m` 0;
  `cells_lidar_only_beyond_1m` 174. `src/iou_cells.py` lists every lidar-only cell with its returns. **None of them
  is building**:
  - E (91 cells): S Craig St street trees at u 23-28, spaced 5-8 m, with mixed crown returns 2.5-6.8 m. There are
    small planter trees at the NE corner (u 17-19, v 23-24).
  - S (48 cells): Filmore St. A 13 m tree at the SW corner (u -18..-14), a 12 m tree at the SE corner (u 20), and a
    parked ~3 m shuttle van at u -16..-6, v -27..-28.5 (the white CMU van in the obliques). Overhead wire returns
    are also present.
  - N (35 cells): an overhead line or fence (sparse 3-5 m returns along v 27.5 for the full length), a utility pole
    or tree at u -21, and a 15 m tree at u 16-18.
  - The export pass should therefore pass `--accept-iou "lidar-only cells are street trees on S Craig/Filmore, a
    parked shuttle van, and the overhead line/poles north of the building; model-only cells 0"`.
- Worst roof cells: fan-curb edges on the penthouse (+0.5 m DSM smear), and one small roof hatch on the south block
  near u -8.4, v -3.2 (DSM +0.9 m over 1-2 cells). The hatch is not modelled; the facade pass can add it.

## Uncertainties

- Whether the west annex is enclosed or an open shed.
- The exact eave height on the west (painted) wall. Lidar gives 13.7 for the north block; the south block's W
  parapet top is 16.05, and it was modelled at 15.95.
- There are no returns between v -1.25 and 0.25 under the penthouse's south face. This is lidar shadow from the
  7 m sheer wall. The south block roof is taken to run up to the north block.
- The 18-20 m returns along the penthouse's north edge (v 16.5-17) are probably a coping or railing, not volume.

## Sources

- CMU master building list (July 2019): "300 S. Craig St., map code 3SC".
  https://www.cmu.edu/assets/pdfs/cmu-master-building-list-2019.pdf
- CMU Campus Green Design, green buildings: "300 South Craig Street, LEED Silver, 2007".
  https://www.cmu.edu/environment/campus-green-design/green-buildings/index.html
- USGS 3DEP PA_17County_D24 lidar (Apr-May 2024, QL1), via `ref.json`.
- Google Maps 3D obliques (8 headings plus top-down) and Street View (Mar/Apr 2024, Nov 2024, Sep 2026), used as
  reference only.

## Scripts (`src/`)

`prof.py` (writes `_pts.npy`, prints the overview map), `map.py` (ASCII height maps), `edges.py` (wall extents),
`prof2.py` (cross-wall profiles), `stats.py` (region height stats), `iou_cells.py` (lidar-only cell audit),
`massing.py` (builds `CRAIG_300_MASSING`, runs the lidar check, saves the .blend). Massing check renders are in
`renders/massing/`.

## Facades (`src/facades.py`)

Re-runnable: it re-execs `massing.py`, opens the west arcade, rebuilds every other child collection of `CRAIG_300`,
adds box UVs, runs the lidar check and saves. Brick walls get a skin 0.10 m proud of the massing face with recessed
openings, so the massing stays the shadow source.

Evidence: Street View on S Craig St (Sep 2026), Winthrop St and Filmore St (Nov 2024, Nov 2017). These were used as
reference only; nothing was saved or traced. Positions were measured by projecting the lidar corners into each pano,
then inverting the window columns onto the wall line. Heights come from level and 10-degree-up views, scaled on the
door sills and on the lidar eave or canopy.

**Correction to the massing notes:** both blocks have **three** brick storeys, not four. There is a tall ground
floor, then window rows with sills 5.2 and 10.1 m above the Craig sidewalk (heads 7.5 and 12.55 m). The mansard
storey sits above that. Modelled levels: W2 Z 11.35-13.65, W3 Z 16.25-18.70, dormers Z 20.22-22.40, eave cornice
with a projecting metal gutter at Z 20.05.

| Elevation | Modelled |
|---|---|
| NB, S Craig St, south of the tower | 2 bays (v 1.9 / 5.1), four round-arched glazed doors (v 0.95 / 2.75 / 4.6 / 6.4, crown Z 9.2), lanterns, 2 arched dormers |
| East tower | dark glazed slot (1.0 m wide, Z 10.25-22.55, round top, transoms), cast-stone band at the metal cap, `SIGN_1` "300" in stacked numerals at about 2.8 m, `SIGN_2` address plaque (a note, since it is not legible) |
| NB, S Craig St, north of the tower | 5 bays (v 11.9 .. 23.8), black-framed shop window with the round logo (v 11.75-15.25), double door under the north canopy, a window, the NE-corner arched door; 3 dormers (14.6 / 17.6 / 20.7); `SIGN_4` WUSHILAND BOBA on the north canopy fascia |
| NB, Winthrop St (N) | 11 bays at 3.2 m (u 10.8 .. -21.2), segmental-arched ground windows with soldier-arch bands, a service door at u -11.6, louvres over u 10.8 / 4.4; 8 dormers (none in front of the NW tower) |
| NB, west (parking lot) | open **arcade** of 8 round arches (2.4 m, crown Z 10.0) at v 19.3 .. -3.1 under 8 window bays and 8 dormers. `M_North` is split into `M_North_Base` (notched 3 m deep, v -4.45..20.65, up to h 3.6) and `M_North`. The piers / spandrel wall are 0.6 m deep, with a dark (`MAT_Void`) back wall and soffit. There is a louvre at the NW end |
| SB, S Craig St | 4 window pairs (2.1 m centres) at 4.0 / 9.1 / 14.2 / 19.3 m from the Filmore corner plus a single at 22.7, cast-stone lintels with keystones and sills, cast-stone diamond panels between the rows, plinth; GG's Cafe storefront (corner bay, transom, double door), short ground windows (Z 7.85-9.45) |
| SB, Filmore St (S) | 7 pairs at 5.4 m (u -15.0 .. 17.4) plus a single at u 21.0, the same lintels; ground: short windows under 5 pairs, a service door (u 12.6), a poster display window (u 16.6), the corner storefront return; 3 conduits |
| SB, west | pairs at v -10.45 / -15.1 on three rows, blank to the south, cast-stone parapet coping |
| West annex | **enclosed** brick lean-to (this answers the massing question): roll-up door (u -20.95..-18.05) and a small door with a hood on its S face, blank W face |
| Roofs | standing seams (0.48 m) on every steep mansard face, hip-clipped; 21 round-arched metal dormers; corrugation ribs and coping on the penthouse; north-block S-wall coping; east-tower rim; south-block roof hatch (2 x 2 m, +0.6 m) |

- Materials (9): `MAT_BrickRed`, `MAT_CastStone`, `MAT_GlassDark`, `MAT_MullionDark`, `MAT_MetalRoof`, `MAT_MetalPanel`,
  `MAT_RoofMembraneDark`, `MAT_MetalGrey`, `MAT_Void`. All are shared names; the pack regroups them to 8 meshes or fewer.
- Stats: 12,320 triangles, SHADOW 224, COLLIDER 8,194 (`hero.mjs stats` ok).
- Lidar: no regression. `iou_lidar_tolerant` is 0.9324 (was 0.9274), 162 lidar-only cells (was 174), 0 model-only
  cells, roof median 0.018 m, p95 0.19 m. The export still needs `--accept-iou` with the reason above.
- Check renders are in `renders/facades/` (craig_tower, craig_sb, craig_ne, winthrop_n, west_nw, west_arcade,
  filmore_sw), from the Street View camera positions.

Uncertainties:
- The west wall is red brick in Nov 2024 Street View. The "painted grey/white wall with blue arched windows" (user photo,
  Apr 2024) was not seen and was not modelled.
- The arcade's depth (3 m) and whether it is one open space behind the piers are inferred (dumpsters and cars are
  visible through the arches).
- The Filmore pair spacing (5.4 m) is fitted from two oblique panos (±0.5 m). The south block's floors are assumed to
  line up with the north block's.
- The north face's ground openings at the west end, and the south block's north face on the entrance court, are only
  seen at a grazing angle. The court face is modelled as plain brick.
- The penthouse S face and the north-block S wall above the south-block roof are not seen at street level. They are left
  plain.
