# Fairfax Apartments (`fairfax_apartments`, OSM way/152567349) + Annex (OSM way/172944551)

Massing pass notes for the facade pass. Script: `src/massing.py` (re-runnable, rebuilds
`FAIRFAX_APARTMENTS_MASSING`, runs the lidar check, saves). Analysis helpers in `src/`: `grid.py` (coded height
grid in the building frame), `fit.py edge` (per-slice edge extremes), `zstat.py` (z percentiles in a box),
`iou_cells.py` (map + tree/flat classification of verify's lidar-only cells). `_pts.npy` is the ref.json point cloud.

## Frame

- World W: X east, Y north, Z = NAVD88 - 272 m.
- Building grid G, rotated +5.55 deg CCW (the Fifth Ave grid, same as `fifth_clyde`):
  `u = x cos + y sin`, `v = -x sin + y cos`; `x = u cos - v sin`, `y = u sin + v cos`.
  u runs east along Fifth Ave, v north; the Fifth Ave face is the high-v face. All coordinates below are G (u, v)
  unless marked world.
- Compass: +v points to bearing 354.45, -v (looking at the front from Fifth Ave) to 174.45.

## The building (sources)

- Philip Morrison Jullien (Washington DC), built 1926-27 as the Fifth Avenue Apartments, renamed the Fairfax in
  1928, Jacobethan Revival, 9 storeys, 27 studio / one-bedroom units per floor, ground floor mostly offices.
  Brown brick with limestone spandrels, quoins and stringcourses. Main block on Fifth Ave + two perpendicular rear
  wings. Symmetric 15-bay front with three slightly projecting pavilions topped by stone finials; side and rear
  elevations plainer. CMU bought it ~2000 for housing; NRHP 29 Dec 2021 (ref 100007257).
  https://en.wikipedia.org/wiki/Fairfax_Apartments ; NRHP nomination (City of Pittsburgh,
  apps.pittsburghpa.gov ... National_Register_Nomination_-_Fairfax.pdf, not reachable from here).
- Entrance: a very flat "Jacobean Gothic" (Tudor) arch with carved capitals and shields above
  (fatherpitt.com, "apartment buildings" posts).
- Annex: CMU Housing floor plans, Strada Architecture, "Fairfax Apartments & Renovation" (Jan 2023), sheet SF.01A
  "Annex Floor Plan": a long narrow 3-storey block (basement boiler/laundry/crawl space, apartments 01-05 /
  21-25 / 31-35, Stair 1 + Stair 2, a Lobby + Vestibule at one end). Plan size at 1/8" = 1': ~38 x 122 ft
  (11.6 x 37 m) = the lidar annex (11.64 x 37.56 m).
  https://www.cmu.edu/housing/our-communities/residences/floor-plans/fairfax-apartments/faf-annex-fl-1-2-3.pdf ,
  https://www.cmu.edu/housing/our-communities/residences/floor-plans/fairfax-apartments/faf-fl-1.pdf
- Google Maps 3D obliques (reference only, 8 headings + top-down, Dec 2026): brown/dark brick, light limestone
  piers (quoins) running full height at the pavilion edges and corners, limestone base storey with large openings,
  stone-clad centre window stack, shaped gables on the three front pavilions, metal fire escapes on the courtyard
  faces of both wings, big tree filling the courtyard, rust-brown flat roofs with brick penthouses at the bar /
  wing junctions; annex = plain red-brown brick, flat roof, 3 storeys, set back from Fifth Ave.

## Plan (lidar, `fit.py edge 5.55`, roof points z 33-45, p50 per 1 m slice)

| Edge | G value | note |
|---|---|---|
| Fifth Ave (N) face | v 234.02 [233.91..234.18] | OSM ~1 m south; pavilion projection < 0.2 m (not resolvable) |
| bar W end | u -233.56 | OSM ends 3.5 m short (u -230.05); lidar is right (roof + parapet 36.69 there) |
| bar E end | u -172.52 | OSM u -170.86 |
| bar S face W stub | v 221.15 | u -233.56..-226.14 |
| bar S face, courtyard | v 219.09 | u -211.12..-195.02 |
| bar S face E stub | v 221.01 | u -180.00..-172.52 |
| W wing | u -226.14 .. -211.12, S end v 185.12 | 15.02 m wide |
| E wing | u -195.02 .. -180.00, S end v 185.04 | 15.02 m wide |

Symmetric: bar centre u -203.04, wing centres -218.63 / -187.51. Bar 61.04 x 14.93 m, wings 15.0 x ~34 m.
World corners: bar NW (-255.1, 210.3), bar NE (-194.3, 216.2), W wing SW (-243.0, 162.4); main entrance
(centre of the N face) (-224.7, 213.3).

Wall returns (z 12-34) are flush with the roof edges where trees don't hide them (bar W end -233.51, E wing E face
-180.02): plain masonry walls rising straight to the parapet, no significant cornice overhang. The facade skin can
sit on the massing planes; keep any relief (quoins, pavilion projection, sills) within ~0.2 m.

## Heights

- Ground (DEM): Fifth Ave side 6.96-7.39 (centre 6.96), courtyard 7.05, wing S ends 6.4-6.8 (W) / 5.1-6.0 (E);
  the site falls to the south-east. Massing base `z_ground` = 3.65 (min ground - 1 m, buried).
- Main roof membrane 35.56 (p50 35.53-35.63 on every part). Parapet ring top 36.73 (p50 36.65-36.75), ~0.45-0.5 m
  thick. Building height ~28.6 m to the roof / 29.8 m to the parapet above the Fifth Ave sidewalk.
- Storeys (estimate, no section found): 9 storeys + roof: ground storey ~4.2 m (7.0 -> ~11.2, limestone base),
  floors 2-9 at ~3.05 m (11.2 -> 35.6) incl. roof slab. Check the window rows against Street View before fixing.
- Front bays: 15 bays over 61.04 m ~ 4.07 m per bay (paired double-hung windows in most bays; the centre pavilion
  has a stone-framed window stack). Pavilions: W centred u -225.55, centre u -203.3, E u -181.05 (~3 bays each
  for the end ones, 2-3 for the centre).

## Roof elements (all in `FAIRFAX_APARTMENTS_MASSING`)

| Object | G extent | top | what |
|---|---|---|---|
| `M_Main` | U outline above | 35.56 | walls `MAT_BrickBrown`, roof `MAT_RoofMembrane` |
| `M_Parapet` | ring 0.45 m | 36.73 | brick parapet; the facade pass should add limestone coping |
| `M_GableW/C/E` (+ `_Finial0/1`) | u c±4.7 (C ±4.1), v 233.42..234.02 | W 39.10, C 40.05, E 39.05; finials 39.05-39.10 | shaped pavilion gables, simplified (shoulder / crest / peak steps). Lidar max per 0.5 m: W -230.2..-220.9 (finials 39.0, peak 39.15 at -225.8); C -207.5..-199.3 (peak 40.12 at -205.5..-203.5); E -185.8..-176.3. Replace with the real curved Jacobethan outline + carved finials |
| `M_PenthouseW` | L: u -224.10..-209.85 v 222.78..225.73 + u -220.00..-209.85 v 225.73..228.81 | 40.00 (coping 40.2-40.4) | brick elevator/stair penthouse |
| `M_PenthouseE` | u -191.47..-182.03, v 222.99..225.77 | 39.82 | brick penthouse |
| `M_StairW` / `M_StairE` | u -221.6..-220.3 / -187.0..-185.3, v 216.9..222.8/223.0 | 37.90 (slopes to ~37.4 at the S end) | stair bulkheads at the bar/wing junctions |
| `M_ChimneyE` | u -190.5..-189.4, v 205.5..207.6 | 40.20 | brick chimney on the E wing |
| `M_HatchW`, `M_HatchW2` | u -221.5..-218.6, v 203.0..207.6 / u -220.5..-218.6, v 200.5..202.9 | 36.97 / 37.30 | W-wing roof hatch / skylight |
| `M_UnitEWing` | u -190.2..-187.4, v 198.0..202.0 | 37.10 | E-wing roof unit / skylight |
| `M_SkylightBar`, `M_UnitBar` | u -207.0..-203.5 v 224.5..229.0 / u -203.5..-201.3 v 225.0..226.6 | 36.96 / 37.15 | bar roof skylight + unit |
| `M_UnitBarW`, `M_UnitBarE` | u -216.5..-213.5 v 220.0..221.5 / u -191.5..-190.0 v 220.0..222.0 | 36.40 | small units |

## Annex (OSM way/172944551, 4630 Fifth Ave) and the one-storey pieces

- `M_Annex`: u -170.78..-159.14, v 191.90..229.46 (11.64 x 37.56 m), roof 14.84 (p5-p95 14.82-14.87),
  `M_AnnexParapet` 0.30 m, top 15.30; `M_AnnexHatch` u -163.2..-161.6, v 193.4..194.8, top 16.6.
  Ground 6.45 at the Fifth Ave end, 4.35 at the rear -> 3 storeys of ~2.8 m. Red-brown brick (`MAT_BrickRed`).
  Its Fifth Ave face sits 4.56 m behind the main block's front; a 1.7 m slot separates it from the bar E end.
- `M_AnnexEntry`: one-storey entry pavilion in that slot at the Fifth Ave corner, u -172.52..-169.70,
  v 229.4..234.6, top 9.20 (lidar 8.8-9.4, ground 6.45). Probably the annex lobby/vestibule (the plan has its
  lobby + vestibule at one end). `M_AnnexCanopy`: strip along the annex front, v 229.46..230.4, z 8.75..9.10.
- `M_CourtLinkS/N`: one-storey flat-roofed block in the 9 m light court between the E wing and the annex:
  u -176.6..-174.4 v 201.2..208.0 top 7.58, and u -176.8..-173.6 v 208.0..215.3 top 7.85 (ground 4.75 -> ~3 m).
  What it is (service block / covered link / trash enclosure) is unconfirmed: check Street View down the light
  court from Fifth Ave and pick the material.
- **Manifest**: the annex is part of the Fairfax (CMU housing), so register it with
  `node scripts/hero.mjs manifest fairfax_apartments --hide way/172944551`. No other OSM way overlaps the main
  block (neighbours in ref.json: PNC Bank way/34264357 to the W is a separate building, 5 m away).

## Lidar check (`hero.mjs verify`, `--accept-iou` with the tree reason)

roof_residual median 0.04 m, p95 0.20 m, iou_lidar_tolerant 0.9208, cells_model_only_beyond_1m 0,
cells_lidar_only_beyond_1m 194. `iou_cells.py` classifies the 194: 138 rough (z p90-p10 > 1 m) tree cells,
27 DSM-only cells with no class-1 returns (tree edges), and ~29 "flat" cells that are sparse tree-crown hits in the
courtyard at z 18-29 (no structure exists there below the 35 m roof), 3 cells of PNC Bank's roof (z 13.6,
u -237.4) and 2 cells of a ~2.5 m object in the nook W of the W wing (u -234..-232, v 215.5). The trees: the
courtyard tree (crown to z ~29, fills the S half of the U and spills past the wing ends), trees W and S of the
W wing, S of the E wing, Fifth Ave street trees, trees E of the annex. Nothing modellable remains, so the IoU
target miss is trees; the waiver reason is in verify.json (`iou_waiver`).

## For the facade pass

- Materials: `MAT_BrickBrown` (dark brown brick, main block), `MAT_Limestone` (base storey, quoins at corners and
  pavilion edges, stringcourses, spandrels, window surrounds, gables, finials, coping), `MAT_BrickRed` (annex),
  `MAT_RoofMembrane` (rust-brown), `MAT_MetalPanel` (hatches, units). Windows: dark glass `*Glass*`, white sash.
- N (Fifth Ave) elevation: 15 bays, symmetric about u -203.04; limestone ground storey with the Tudor-arch main
  entrance in the centre bay (shields + carved capitals above), stone stringcourse above the ground storey and
  under the top storey, quoined piers full height at the pavilion edges, stone-framed centre window stack, the
  three gables at the parapet.
- E/W/S and courtyard elevations: plain brick, punched paired windows, limestone limited to sills/stringcourses;
  steel fire escapes on the courtyard faces of both wings (keep them `cm_collide = 0`, `_DETAIL` collection).
- Lettering: if there is a building name (e.g. carved "FAIRFAX" or an address over the entrance / on the annex
  canopy), it must be real font glyphs: a plain `SIGN_<n>` panel with `text` (the runtime draws it with a font) or
  modelled letters from a real font (Blender text object converted to mesh). Never line strokes.
- Uncertain: exact storey heights; whether the centre pavilion is 2 or 3 bays; the light-court block; the annex
  entry pavilion's materials; pavilion projection depth (< 0.2 m in the lidar).

## Facades (pass 2, `src/facades.py`)

Re-runnable: `blender -b blender/fairfax_apartments.blend --python blender/reference/fairfax_apartments/src/facades.py`
(re-execs `massing.py`, replaces the block-step gables, rebuilds every other child collection, box UVs 1 unit = 1 m,
lidar check, saves).

- **Evidence** (reference only, nothing saved or traced): Street View Sep 2026 on Fifth Ave, pano
  `GXSruw2IVyYRTLgaJ_wUKg` (40.4470201, -79.948117) headings 174 / 225 (centre pavilion, entrance, base, upper floors,
  gables from below); pano `-txXJE4Ww2csMvnI3-7H-A` (40.4469636, -79.948586) heading 125 (NW corner, W end face);
  pano `hW__d8y9s4OfFJ8tTnnMmw` (40.4470382, -79.9478976) heading 130 (E end of the front, base detail, annex).
  Google Maps 3D obliques (massing pass) for the gables, fire escapes and roof. The 3D view would not load in this
  session, so the courtyard and rear faces are not checked against imagery.
- **Method** (as greek_house_27630030): every vertical face of every massing volume is clipped against the others, and
  each exposed band gets a skin 0.10 m proud with recessed openings (0.08 m reveal). The massing stays the shadow /
  collider source. The skin material is picked per (s, z) cell. Collections: `_FACADE_N/E/S/W` (skins, entrance surround,
  sills; collide), `_WINDOW_DETAIL` (sashes, muntins, mullions, AC grilles, lanterns, plaques, quoins, bands, fire
  escapes, carved panels; `cm_collide = 0`), `_ROOFS` (`F_Coping`: limestone coping on every parapet / penthouse),
  `_ROOF_DETAIL` (roof doors, chimney cap, skylight glass, vents, the dark annex canopy fascia; `cm_collide = 0`).
- **Storeys** (main block; the sidewalk is at 6.96): stone plinth to 8.00 with dark basement grilles, ground-floor windows
  8.10-10.35, carved diamond spandrel panels, 2nd floor 11.95-13.75, stringcourse 14.05-14.40, floors 3-9 at 3.04 m
  (bases 14.25 + 3.04 k; windows base +0.85 .. +2.50), a thin band under the top storey at 32.28-32.44, a stone band
  at the roof line 35.62-35.84, brick parapet to 36.73 under the limestone coping. Nine storeys, as in Street View.
- **Fifth Ave front**, symmetric about u -203.04, W to E (offsets from the axis): pairs at -28.71 (corner bay), -24.56,
  -20.46 (W pavilion), -15.81, -11.96, a slit at -8.86, a pair at -6.56, a slit at -3.31, the **triple window stack** at 0
  (limestone from the base to the roof, carved shield panels between the floors), and the mirror image. Quoined limestone
  piers (alternating 0.62 / 0.40 m blocks) at +-27.21 (corners), +-17.81, +-9.96 and +-4.36, from the plinth to the roof
  band. The base (ground + 2nd floor) is limestone around each window column, with brick piers between. All
  front windows are white 6-over-6 double-hung sashes (stone mullion between the two sashes of a pair). A dark AC sleeve
  grille sits under one sash of every pair from the 3rd floor up.
- **Ground floor**: the lobby bays beside the entrance (offsets +-6.56 tall glazing, +-8.86 glazed doors) reach down to
  the sidewalk. The other bays have windows over the plinth grilles. **Main entrance**: a flat four-centred (Tudor) arch,
  3.0 m wide, springing at 9.45 with the apex at 10.10. It has a moulded limestone ring projecting 0.40 m, jambs with
  three colonnettes each side, capitals and bases, a square hood mould, and a carved cartouche (shield with scrolls)
  above it. Inside are bronze-framed glazed double doors with a fanlight and a stone threshold. A black iron lantern
  sits at +-3.31 (with a bronze plaque under it), +-7.92 and +-17.81.
- **Gables**: the massing's block steps are replaced by `M_Gables` (in `_MASSING`, so the shadow keeps them). Each gable
  has curvilinear flanks (an ogee from a shoulder pedestal) rising to a round-topped crest, with a square pedestal and a
  tapered finial at each end. W/E: shoulder 38.30, crest 38.80, peak 39.15 / 39.05; C: shoulder 38.90, crest 39.55,
  peak 40.10; finial tops 39.30-39.35. They are 0.74 m thick (v 233.42 .. 234.16, flush with the skin).
- **Bar end faces** (W from Street View, E mirrored): a pair at v 231.6, singles at 227.0 / 223.6, the stringcourse
  and roof band, corner quoins. **Other main-block faces** (courtyard, wings, rear stubs: not checked against imagery):
  pairs every ~3.6 m on all nine rows, without muntins, with some AC grilles. Faces whose grade comes within 0.3 m of
  a sill skip that row. **Fire escapes**: black steel platforms (0.85 m deep), rails, posts and stairs at floors 2-9,
  centred v 205.5 on the W wing's E face and the E wing's W face.
- **Annex**: red-brown brick (`MAT_BrickRed`), single double-hung windows every ~2.7 m on three rows (7.55 / 10.30 /
  13.05), a glazed door under the dark canopy strip on the Fifth Ave face (u -166.5), and limestone coping.
  **Annex entry pavilion**: brick, a glazed double door with a transom on its Fifth Ave face and a dark canopy over it.
  **Light-court block**: still unidentified. Plain brown brick (no view reaches it).
- **Roof**: brick skins on the penthouses, stair bulkheads and chimney, limestone coping, steel doors on the penthouse
  S faces, a chimney cap, skylight glass and vents.
- **Lettering**: none readable. No building name or address is carved or signed on the front in Street View (the arch
  fanlight is plain glass). Two small red plaques on the ground-floor piers and two bronze plaques beside the door
  could not be read, so no `SIGN_*` panels were made. If wording is confirmed later, add a flat `SIGN_<n>` panel with
  `text` (the runtime draws real font glyphs), never stroked geometry.
- **Renders** (`renders/facades/`, WORKBENCH, eye 1.6 m above grade at the pano spots): front.png, nw.png and east.png
  match the three panos (bay rhythm, quoins, base, entrance, annex); rear.png and top.png show the courtyard, the fire
  escapes and the roof.
- **Result**: 42,168 triangles, 8 materials (`MAT_BrickBrown`, `MAT_BrickRed`, `MAT_DarkBronze`, `MAT_GlassDark`,
  `MAT_Limestone`, `MAT_MetalPanel`, `MAT_RoofMembrane`, `MAT_WhitePanel`), shadow 780, collider 14,374. Lidar: roof
  median 0.04, p95 0.22, IoU tolerant 0.9255 (up from 0.9208; the tree waiver is kept), 0 model-only cells.
- **Uncertain**: the exact bay layout inside the end pavilions (two pairs each assumed), the storey heights (no section),
  the courtyard / rear window rhythm, the use of the light-court block, and the pavilion projection (not modelled; < 0.2 m).

## After the review (export lane)

REVIEW.md defects 1-7 are fixed (see "Fixes after review" there). Superseded statements above:
- `M_AnnexEntry` is gone: it was a ~3 m round shrub plus a utility cabinet (a cabinet box is now in `F_Roof_detail`).
- `M_AnnexCanopy` is a closed hipped canopy (MAT_DarkBronze), u -171.5..-165.0, v wall..230.9, eaves 9.0, top 9.8.
- The fire escapes are centred on the S end faces of both wings, not on the courtyard faces (Henry St pano).
- The annex Fifth Ave face has a limestone ground storey to 9.20, window pairs and a round oculus on floors 2-3.
- The front sashes are 6-over-1. The entrance arch is four-centred. The cartouche sits above the 2nd-floor triple window.
- The manifest is `data/heroes/fairfax_apartments.json` (hideProcedural way/172944551). The glb is `public/models/fairfax_apartments.glb`.
