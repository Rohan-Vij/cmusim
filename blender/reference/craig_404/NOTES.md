# 404-406 S. Craig St. (`craig_404`, OSM way/324870286): massing notes

**Not a CMU building: set `"cmu": false` in the manifest.** OSM has only `building=retail` and no name. The way holds
two private businesses' buildings:

- **404 S Craig St, Ali Baba Restaurant.** Syrian / Middle Eastern, open since 1972 (Google Maps listing, alibabapgh.com).
  It is the one-storey strip along the north side, with the beige stone-tile front on S Craig.
- **406, the white two-storey house to the south.** Street View (Sep 2026) shows it holds three tenants:
  - **Phantom of the Attic Games**, a game store. Its blue backlit window sign reads "PHANTOM OF THE ATTIC GAMES" on
    the raised first floor, reached by the red steel stair.
  - **Blood Eagle Tattoo Studio** upstairs. The lower sashes of the two second-floor windows are lettered "BLOOD
    EAGLE" and "TATTOO STUDIO", and a black "BLOOD EAGLE / TATTOO" panel hangs by the first-floor door. (The massing
    pass read this as "Blood Castle"; the facade pass's closer Street View crops read EAGLE on both.)
  - A small basement shop at sidewalk level, with an "Open" sign and a clothes rack in the doorway. Google lists
    "What's Good?", a thrift store, in this building; the facade pass read "...HAT'S GOOD" and a coat-hanger logo
    on the basement shop's window, so the basement shop is What's Good?.

Neighbours:

- **North:** `craig_400` (BAO, a hero). Its south wall at v -0.60 is our party wall. Its coping is at h 5.0, and our
  strip roof is at 2.9-3.3.
- **South:** way/324870284, a procedural one-storey flat-roofed row (h 2.2-2.6) that starts at v -12.5. It holds
  410 S Craig, signed "410 Mario Czonstkowsky, DMD / LiveWell Dentistry of Oakland", then Caliban Book Shop and
  Karen's Book Row. It is not ours, so do not hide it.
- **West:** a surface parking lot at about Z 6.65-6.99, with cars and sheds at h ~2.2 against our west wall.

Sources:

- The lidar.
- Google Maps 3D: top-down and obliques from the E, NE, SE, S, SW, W and NW.
- Street View Sep 2026 from the east S Craig sidewalk (40.44503,-79.94874, headings 260 and 275). This shows the
  full front of both buildings.
- The Google Maps listing for Ali Baba (404 S Craig St, "since 1972").

I found no architect, construction year or floor count. The house reads as a late-19th / early-20th-century
brick house. It is painted white, has a stone basement and boxed cornices, and a later shop front was cut into it.

## Frames

- Grid G is **the same grid as craig_400**. Origin O = (-314.244, 8.835), which is this building's OSM NW corner and
  craig_400's SW stub corner. It is rotated TH = 4.875 deg. u = dx cos + dy sin (+u = east, toward S Craig St),
  v = -dx sin + dy cos (+v = north, toward Filmore St). **The S Craig front is the EAST face.** Heights:
  h = Z - 6.30.
- OSM puts the outline at u 0..29.6, v -11.4..0. The model follows the lidar instead:
  - north v -0.60, the shared wall;
  - west u 0.85;
  - east u 29.35;
  - south v -12.2 to -12.45, which is about 1 m south of the OSM line (the house eave is at -12.45).
- World corners:

  | Point | G (u, v) | World (x, y) |
  |---|---|---|
  | strip NW | (0.85, -0.6) | (-313.35, 8.31) |
  | strip NE | (29.35, -0.6) | (-284.95, 10.73) |
  | strip SE, the Ali Baba front's south end | (29.35, -6.6) | (-284.44, 4.75) |
  | house NE, wall corner | (27.2, -4.25) | (-286.78, 6.91) |
  | house SE | (27.2, -12.2) | (-286.11, -1.01) |
  | front-block SW | (15.0, -12.2) | (-298.26, -2.05) |
  | flat-block SW | (5.85, -12.3) | (-307.37, -2.92) |
  | flat-block NW | (5.85, -6.65) | (-307.85, 2.71) |
  | west-wall SW | (0.85, -12.4) | (-312.34, -3.45) |
- Ground, from the DEM 1 m outside the walls:
  - The S Craig sidewalk falls from 5.79 (v -0.6) to 5.50 (v -12.2).
  - The west lot is 6.95-6.99 at the north, falling to 6.64 at the south.
  - The yard (u 3) is 6.5-6.8.
  - The model base is Z 5.20 (the lowest ring cell, 5.50, minus 0.3).
  - So the west side is about 1.2-1.4 m higher than the S Craig sidewalk. The house has a **basement storey at
    sidewalk level** on S Craig. Its raised first floor is at about Z 7.4-7.6 (the red stair has about 10-11
    risers) and is roughly level with the rear lot.

## Massing (src/massing.py, collection CRAIG_404_MASSING)

| Object | Extent (G) | Heights (Z) | Notes |
|---|---|---|---|
| `M_Strip_W` | u 0.85..14.0; v -0.60 to -7.60 (u < 5.85) or to -6.65 (u 5.85..14) | base 5.20, roof **9.60 → 9.22** (h 3.30 at the west wall to 2.92 at u 14) | Ali Baba's rear strip. The roof falls toward S Craig (lidar p50 3.29, 3.18, 3.13, 3.08, 3.03, 2.98, 2.96, 2.90 every 2 m) |
| `M_Strip_E` | u 14.0..29.35; v -0.60 to -6.65 (u < 15), to -4.25 along the house (u 15..27.2), to -6.60 at the front (u 27.2..29.35) | roof **9.22** (h 2.92) | the strip continues in front of the house's north bay, so the Ali Baba front is 6.0 m wide |
| `M_FrontParapet` | u 28.95..29.35, v -6.60..-0.60 | 9.12..**10.02** (h 3.72) | Ali Baba front parapet (lidar 3.6-3.8) |
| `M_House_Front` | u 15.00..27.20, v -12.20..-4.25 | base 5.20, wall top 14.60 | the 406 house's front block |
| `M_Roof_Front` | eave rectangle u 14.75..27.45, v -12.45..-4.00 (0.25 m eaves) | eave **14.75** (h 8.45), soffit 14.55, top **16.72** (h 10.42) | hipped roof, slope 0.51 (27 deg). It is clipped flat at 10.42 over u 18.6..23.6, v -8.6..-7.9 (lidar ridge band 10.2-10.4; fit median abs 0.04 m) |
| `M_House_RearWing` | u 10.15..15.00, v -12.20..-6.65 | wall top 14.00 | two-storey rear wing |
| `M_Roof_Rear` | L-shaped: eave rectangle u 9.90..15.0, v -12.45..-6.40, then u 15.0..20.0 with the south eave pulled in to v -12.0 | eave **14.15** (h 7.85), ridge **15.65** (h 9.35) along v -9.4, u 12.9..20.0 | hipped. The west hip is real (lidar 8.1 at u 10.25 to 9.35 at u 13.3). East of u 15 the south eave steps inside the front block (export-pass fix: it used to stick 0.25 m out of the front block's south wall as a ledge). It ends in a gable at u 20 that is buried inside the front block, and the visible ridge meets the front roof's west slope at about u 16.6 |
| `M_House_RearFlat` | u 5.85..10.15, v -12.30..-6.65 | flat roof **14.05** (h 7.75) | rear two-storey flat-roofed block. The roof is dark (Google 3D) |
| `M_Chimney_N1`, `M_Chimney_N2` | u 18.50..19.60 / 23.40..24.35, v -5.35..-4.75 / -5.20..-4.65 | tops **17.40 / 17.10** | two chimneys on the front block's north wall, rising just inside the north eave (visible from the street, back right) |
| `M_Chimney_R` | u 10.50..11.40, v -10.00..-9.00 | top **16.80** | chimney on the rear wing's west hip |
| `M_Stack_Flat` | u 6.60..7.40, v -10.10..-9.20 | top **15.30** | stack / small box on the flat roof (lidar 8.6-9.1) |
| `M_RTU_1`, `M_RTU_2`, `M_Vent_1` | u 4.0..5.5 v -6.5..-3.5; u 7.5..9.0 v -5.0..-3.0; u 1.6..2.5 v -4.9..-2.9 | tops 10.87 / 10.35 / 10.75 | rooftop units and an exhaust fan on the strip |
| `M_LeanTo` | u 13.0..15.0, v -6.65..-5.00 | top 10.35 (v -5.0) → 11.55 (v -6.65) | a sloped lean-to on the strip roof against the rear wing's north wall (lidar 4.1 → 5.2). Possibly a stair or hatch housing |
| `M_RearLowRoof` | u 1.50..5.85, v -10.60..-7.60 | roof 8.58 (north) → 8.30 (south) (h 2.28 → 2.00) | low lean-to roof at the rear (lidar p50 2.27 → 2.06) |
| `M_WestWall` | u 0.85..1.50, v -12.40..-7.60 | top **9.40** (h 3.10) | the rear wall / fence on the lot line, closing the yard (lidar 3.0-3.3) |
| `M_PorchCanopy` | u 27.20..28.80, v -11.00..-8.30 | 10.15..10.45 | the red steel canopy over the raised entry landing of 406 (lidar 4.0-4.2) |

Triangles: 264 visual, shadow 262, collider 262.

**Open, not modelled (no lidar returns above 1.5 m):**

- **The yard**, u 1.5..5.85, v -10.6..-12.4.
- **The front zone of 406**, u 27.2..29.35, v -6.6..-8.3 and v -11.0..-12.4. This is where the red stair and the
  basement entry are.

Lidar check (`hero/verify.json`):

| Metric | Value | Target |
|---|---|---|
| `roof_residual_median_abs` | 0.132 m | ≤ 0.15, met |
| `roof_residual_p95_abs` | 0.606 m | ≤ 1.0, met |
| `iou_lidar_tolerant` | 0.5609 | needs `--accept-iou` |
| `cells_model_only_beyond_1m` | 2 | 0, **missed** |

`roof_bias_median` is -0.11, because the 1 m max-surface DSM sits above the point medians at roof edges and
rooftop units.

- **IoU.** `src/audit.py` classifies all 297 lidar-only cells:
  - 186 lie inside the BAO outline (way/121054817, the hero `craig_400` to the north);
  - 96 lie inside the south neighbour way/324870284;
  - 15 lie on open ground: street-tree crowns over the S Craig curb (h 5.3-5.5), lot clutter and cars;
  - **0 lie inside our own outline.**

  The masked IoU (cells within 1 m of the model) is **0.9948**. Pass `--accept-iou` with this reason at export, as
  craig_400 did. Suggested reason: "lidar-only cells are the attached BAO (craig_400) and south neighbour
  way/324870284 plus S Craig street trees; masked IoU 0.995, 0 lidar-only cells inside our outline".
- **The 2 model-only cells**, at world (-312, -3) and (-312, -2), are the thin west wall beside the open yard. The
  points put its top at h 3.0-3.3 (about 2.6 m above the yard), along u 0.85-1.4. The 1 m DSM only reaches 2.2 m
  above the DEM in those cells, which is under the 2.5 m lidar threshold. It is a DSM-resolution miss on a
  0.5-0.65 m wide wall. Lowering the wall would contradict the points.

## Elevations (for the facade pass)

### East, the S Craig St front (from north to south)

- **Ali Baba (404), u 29.35, v -0.60..-6.60, one storey.** The front is about 3.4 m tall from the sidewalk (5.8) to
  the strip roof (9.22), with the parapet to 10.02.
  - **Facing:** large beige / cream stone tiles, about 0.6 x 0.3 m, in a stack bond (`MAT_StoneBeige`). There is a
    black base band about 0.4 m tall and a dark horizontal band at about door-head height. The top edge is a dark
    / black coping strip.
  - **Entrance:** a recessed black-framed glass door. It sits at about v -5.0..-6.0 (south part), with a black
    steel frame / glazing beside it.
  - **Signs:** two tall vertical wooden board signs (brown, carved) hang beside the door. I could not read the
    lettering; it is probably "Ali Baba" in Latin and Arabic. Give them `(...)` notes unless you confirm the
    wording.
  - **Lights:** four black gooseneck lamps on the parapet face.
  - BAO's sidewalk dining patio (umbrellas, planters, wooden barrier) is in front of craig_400, not of us. It ends
    at about v -0.6.
- **406 house front, u 27.20 (eave 27.45), v -4.25..-12.20, three levels.**
  - **Basement level.** The face is rough grey stone (rubble foundation), from the sidewalk up to about Z 7.4.
    There is a basement shop door and window under the first-floor deck at about v -7..-9.5, with an "Open" sign.
    A black steel beam / deck edge runs across at about Z 7.5.
  - **First floor (about Z 7.5..10.7).**
    - The red steel stair rises from the sidewalk at the south end (v -12.2) northward / westward to a landing at
      the first-floor door (v ~-10.5..-11.5). The stair has about 10-11 risers, red pipe handrails, and a lattice
      / vine screen at its foot.
    - A red-framed canopy (`M_PorchCanopy`, top Z ~10.45) covers the landing and the shop window. A small sign
      board on the canopy front reads something like "...NAILS". It was not legible, so give it a note.
    - The door is on the south part. North of it is a large shop window with the blue backlit **"PHANTOM OF THE
      ATTIC GAMES"** sign: white text and the Phantom logo, hung inside the glass. Below it is a second smaller
      window band. A black panel beside the door carries the "Blood Eagle Tattoo" logo.
  - **Second floor (about Z 10.7..14.5).**
    - **Walls:** white-painted brick (`MAT_PaintWhite`). The paint is worn, with bluish-grey patches on the north
      half.
    - **Windows:** two tall double-hung windows with dark frames, at roughly v -6.4..-7.6 and v -9.4..-10.6
      (estimated from the photo, at about 1/3 and 2/3 of the front width). Their
      lower sashes are lettered **"BLOOD EAGLE"** (south window) and **"TATTOO STUDIO"** (north window). The
      letters are white, Gothic / blackletter style on a dark ground.
  - **Cornice.** A deep boxed white cornice / frieze band about 0.9 m tall runs under the 0.25 m eave
    (Z 13.8..14.75). It returns along the south face.
- **The north bay of the house front** (v -4.25..-6.6) is hidden behind the Ali Baba front up to Z 9.2. Above that
  the white wall continues.

### South (v -12.2)

- The house's south wall is blank white-painted brick from the neighbour's roof (Z ~8.6) up to the eave. There is
  graffiti / a mural tag near the front (east) end at about Z 9-10.
- There are a few small windows toward the rear (u 6..14), on both storeys.
- The cornice returns along this face.
- The rear flat block (u 5.85..10.15) and the rear wing have the same white paint.

### North

- The front block's north wall (v -4.25, above the strip roof Z 9.2 → eave 14.75) is white-painted. I could not
  check its windows: no view showed this face clearly, so check Google 3D from the NE first. The two chimneys
  `M_Chimney_N1` / `N2` rise from it.
- The rear wing's north wall (v -6.65) is white, with the lean-to `M_LeanTo` against it at u 13..15.

### Strip roof (Ali Baba)

- Light grey / white membrane.
- A row of about 7 dark rectangular skylights runs along the north edge, against the BAO wall, from u ~3 to u ~26.
  Each is about 1.2 x 0.6 m, at about v -1.0..-1.6. Each is a low curb, under 0.3 m (not in the lidar).
- The RTUs and the vent listed above.

### West (u 0.85, facing the lot)

- The strip's west wall is white-painted / grey block, about 2.6 m above the lot.
- The west wall `M_WestWall` closes the rear yard. It may be a block wall or a tall solid fence.
- The rear flat block's west face (u 5.85) rises two storeys behind the yard and has a rear door / windows. The
  Google 3D view from the W shows white walls with a few small windows and service pipes.

### Roofs

- The hipped roofs are dark grey asphalt shingle (`MAT_RoofShingleDark`).
- The front hip has a small flat top (or a very short ridge) at Z 16.72, with a vent on it.
- The rear flat block roof is dark membrane.

## Uncertainties

- **The house's eave overhang (0.25 m)** is inferred: the rear flat block's north face (v -6.65) matches the rear
  wing's north eave (-6.40) minus 0.25. The lidar cannot separate wall and eave on the S Craig front, where the eave
  is 27.45. Street View shows a deep boxed cornice. If the facade pass sees a deeper overhang, keep the eave line
  and move the wall in.
- **The 406 front zone.** The exact stair geometry, landing height and the basement-entry layout are uncertain.
  Check Street View at 40.44503,-79.94874, heading 275, before building them. The stair and landing need collider
  geometry so the player can climb to the first-floor door. The basement door is at sidewalk level.
- **What covers the rear yard** (u 1.5..5.85, v -10.6..-12.4). There are no returns above 1.5 m, so it is treated as
  open. It could be glazed or very low.
- **Ali Baba's sign wording** (not legible) and the exact door position.
- **Which tenant uses the rear / basement** ("What's Good?" thrift store per Google). Do not put that name on a sign
  without confirmation.

## Landscape hand-off

- The S Craig sidewalk in front: the street trees (crowns at h 5.3-5.5 over the curb) and the brick-paved strip at
  the curb.
- The west lot: the cars and sheds against the west wall (h ~2.2).

## Facades (src/facades.py)

To re-run: `blender -b blender/craig_404.blend --python blender/reference/craig_404/src/facades.py`. The script:

1. Re-runs massing.py.
2. Replaces the flat placeholder `M_PorchCanopy` with the real canopy slab. The slab spans u 27.32..28.95,
   v -11.90..-6.75, and its top falls from Z 10.45 at the wall to 10.35 at the street, with a flat underside at 10.23.
   It stays in the massing, so it is still the shadow source.
3. Rebuilds every facade collection, adds box UVs, runs the lidar check and saves.

Every wall gets a skin 0.12 m proud of its massing face. Glass sits 0.02 m out from the massing face.

**Collections:**

- `CRAIG_404_FACADE_E`: the Ali Baba front and south return, and the 406 house front with its frieze.
- `_FACADE_S`, `_FACADE_N`, `_FACADE_W`.
- `_PORCH`: the deck, landing, stair and canopy post.
- `_ROOFS`: the flat-block cap, skylights, chimney caps, flue and vent stack.
- `_TRIM_DETAIL`: frames, sills, bands, coping, pergola, lamps, sconces, the porch beam and nosings, stringers,
  canopy fascias, downspouts and unit louvres.
- `_RAIL_DETAIL`: the red pipe rails and the basement handrail.
- `_SIGN_DETAIL`.

Totals (after the export-pass fixes): 2,414 triangles and 15 materials. The shadow proxy is 270 triangles and the collider 1,884.

**Sources** (reference only; nothing saved or traced):

- Street View, Sep 2026, from the pano on the east S Craig sidewalk (40.4450266,-79.9487317, grid u 39.6, v -9.3):
  - headings 245-291 at fov 10-30: the stair, porch, signs, the Ali Baba corner and its boards;
  - heading 268, pitch 22: the upper storey. A camera fit to the two front wall corners (fov 69.5, heading offset
    -5.6) gives the window edges at v -8.76 / -7.55 / -6.43 / -5.27.
- Street View, Sep 2026, from the street at 411 S Craig (40.4449355,-79.9487207), headings 300-318: the stair from
  the south-east, the south wall and the Ali Baba return.
- Street View, Sep 2026, from 400 S Craig, heading 215: the north wall (blank) and the chimneys.
- Street View, Nov 2024, from Filmore St, heading 160: the lot. Our west face is hidden behind BAO's annex.
- Heights come from the horizon line. The camera eye is at Z 7.85, checked against the Ali Baba coping (10.02) and
  the sidewalk (5.6).

### Elevations as built

**Ali Baba front (u 29.35, v -6.6..-0.6), beige stone tiles (`MAT_StoneBeige`).**

- A black base band to Z 6.12, a black band at Z 8.35-8.60 (the door and bay head), and a deep black coping
  from 9.60 to 10.05.
- A recessed black-framed glass door at v -5.96..-4.87: sill 5.70, leaf to 7.85, transom to 8.35. A sconce on
  each side.
- A window bay at v -4.40..-0.75 (dark glass, three mullions, a transom at 7.85) under a black slatted pergola.
  The pergola projects 0.62 m, at Z 8.32-8.66.
- Two gooseneck lamps on the front (v -3.6, -1.35), one at the corner and one on the return, all at Z 9.4.
- Two corten boards on brackets at the corner: `SIGN_1` on the front and `SIGN_2` on the return. Each carries a
  flower emblem and cut-out vertical lettering. **The wording is not legible, so both are `(...)` notes.**

**Ali Baba south return (v -6.6, u 27.2..29.35).**

- Red brick below Z 7.20, with a cast-stone line on top. This is the wall beside the basement entry.
- Stone above, and a full-height stone corner pier on the last 0.4 m.
- The black band and coping return round the corner, and there is a conduit under the coping. Above the strip roof
  it is closed as a parapet.

**406 house front (u 27.2).**

- **Basement.** Grey fieldstone (`MAT_Fieldstone`) up to Z 7.45, under a cast-stone ledge from 7.45 to 7.65.
  Under the deck is the basement shop:
  - a glass door at v -9.10..-8.45, sill 5.62, head 7.35;
  - a window at v -8.20..-6.85, glass from 6.25 to 7.33, with posters;
  - `SIGN_8` "Open" (the neon) and `SIGN_9` "WHAT'S GOOD" on the glass.
- **First floor.**
  - A recessed entry at v -11.75..-10.20, from Z 7.65 to 9.95: a dark vestibule wall, then a glass door with a
    transom.
  - `SIGN_4` "BLOOD EAGLE / ^TATTOO", a black panel at v -10.10..-9.22, Z 8.36-9.93.
  - The Phantom window at v -9.16..-6.79:
    - a dark lower pane from 7.75 to 8.46;
    - a white transom from 8.46 to 8.62;
    - the upper pane, which is the blue light box `SIGN_5` "PHANTOM / ^OF THE / ATTIC / GAMES" (8.62-10.40).
- **Upper storey.**
  - Two windows at v -8.76..-7.55 and -6.43..-5.27, from Z 11.00 to 13.20. Each has dark upper sash glass and a
    meeting rail at 11.88-12.04.
  - The lower sashes are lettered: `SIGN_6` "BLOOD / EAGLE" (south) and `SIGN_7` "TATTOO / STUDIO" (north).
  - Cast-stone sills.
  - The south third of the front is blank.
- **Eave.** A white frieze board at Z 13.55-14.45 with a bed moulding. It returns along the south and north walls
  and the west face. The 0.25 m boxed eave and soffit come from the massing roof.
- **Porch** (`_PORCH`, collides):
  - **Deck.** A slab from Z 7.45 to 7.65 at u 27.32..28.60, v -11.15..-6.72, on a black steel beam (Z 7.05-7.45)
    along its street edge. There is fieldstone under its south part (v -11.15..-9.40).
  - **Landing.** u 27.32..27.90, v -12.2..-11.15, at Z 7.65, on fieldstone.
  - **Stair.** It rises WEST from the sidewalk: 9 risers of 0.231 m and 8 wooden treads of 0.206 m, from the foot
    at u 29.55 (the 410 frontage) to the landing. It spans v -12.30..-11.15.
  - **Rails.** Red steel stringers, and red pipe rails on both sides with a mid rail. The rails continue round the
    landing's south edge and along the deck's street edge to v -9.7.
  - **Canopy.** One red post on the sidewalk at (u 28.78, v -9.62) and red fascias. `SIGN_3` "OAKLAND NAILS" is the
    board standing on top of the front fascia at v -11.45..-10.40, Z 10.38-10.83. The canopy is still one slab; Street
    View shows the part north of the post lower and shallower, which is not modelled (it would cut across the Phantom
    light box as modelled).

**South (v -12.2 / -12.3).**

- Blank white-painted brick. It is skinned from Z 8.30 up, because the neighbour's roof covers the wall below that.
- A downspout near the front corner.
- Two small upper windows on the rear wing (u 11.3..12.1 and 13.2..14.0, Z 11.3-12.7) and one on the flat block
  (u 7.4..8.2). **These come from the massing pass's Google 3D survey and are approximate.**

**North.**

- The front-block north wall above the strip roof is blank, as Street View from 400 S Craig shows. It has a
  downspout at the NE corner.
- The rear wing and flat block north walls are blank.
- The front block's short west face (u 15, above the strip roof) is blank.

**West.**

- The strip's west wall is white, with a metal cap and two conduits.
- The yard wall is white with a metal cap.
- The low roof's yard face is plain, with a fascia.
- The flat block's west face has a dark steel back door to the yard (v -10.85..-11.75, sill Z 6.30, on a
  cast-stone step), two upper windows (v -8.2..-9.0 and -10.85..-11.65, Z 11.2-12.5) and two service pipes.
  **None of this was visible in Street View: BAO's annex hides it. It follows the massing notes and is approximate.**

**Roofs.**

- A metal cap round the flat block's parapet.
- 7 skylight curbs with dark glazed tops along the BAO wall on the strip roof (u 3.5..24.5, v -1.6..-1.0).
- Light concrete caps on the three chimneys, and a metal flue on `M_Chimney_N2`.
- The thin vent stack on the front hip's south slope (u 25.9, v -11.45), which shows in every street view.
- Louvre faces and fan grilles on the strip's two RTUs and its exhaust fan.

### Corrections to the massing notes

- The tenant upstairs is **Blood Eagle** Tattoo Studio, not Blood Castle.
- The canopy board is legible: **OAKLAND NAILS**.
- The basement shop is **What's Good?**: its lettering is on the window.
- The canopy covers the Phantom window as well as the door. It spans v -11.9..-6.75, not -11.0..-8.3. The lidar only
  returns there sparsely (2-12 points per 0.4 m band), and those points are flat at Z 10.30-10.40, so the canopy is
  modelled almost flat.

### Entrances

| Entrance | Faces | Grid (u, v) | World (x, y) | Sill Z | Notes |
|---|---|---|---|---|---|
| Ali Baba (404), main | S Craig St sidewalk | (29.35, -5.96..-4.87) | (-284.5, 5.9) | 5.70 | Recessed glass door, flush with the sidewalk (DEM 5.66) |
| Phantom of the Attic / Blood Eagle Tattoo (406, first floor) | the porch landing, from the S Craig sidewalk by the stair | (27.2, -11.75..-10.20) | (-286.2, 0.2) | 7.65 | Stair foot at (29.55, -11.7), world (-283.8, -0.3), sidewalk 5.57. 9 risers of 0.231 m. The collider steps 5.80 → 7.42, then the landing at 7.65. The door is 0.12 m into the skin. |
| What's Good? (406 basement) | S Craig St sidewalk, under the porch deck | (27.2, -9.10..-8.45) | (-286.4, 2.4) | 5.62 | Street View shows a black handrail going down, so there are probably 1-3 steps down to the real sill. Below grade, so not modelled. The deck slab (underside Z 7.45) collides and leaves 1.83 m headroom over the 5.62 sill, against the 1.8 m player. The black front beam (Z 7.05-7.45) is detail (`cm_collide 0`), so it does not stop the player; the avatar's head passes through it. The integrate step should walk from (u 31, v -8.8) west to the door. |
| 406 back door | the closed rear yard (private) | (5.85, -10.85..-11.75) | (-307.5, -1.9) | 6.30 | Approximate, never seen in imagery. The yard is closed by the west wall (lidar shows it continuous, top h 3.0-3.3), the low roof and the south neighbour, so the door is not reachable from the lot. It is a private yard door. |

### Landscape hand-off

- In front of 406, the brick-paved sidewalk at v -6.6..-12.4, u 29.4..31: the lattice and vine screen and the
  shrubs at the stair foot, the junipers beside the basement entry, and the "What's Good?" sandwich board.
- **The street-dining deck in the S Craig parking lane** in front of Ali Baba and BAO: planter boxes, a wooden
  barrier, umbrellas and tables. Ali Baba's diners also sit on the sidewalk under the pergola.
- The rear yard (u 1.5..5.85, v -10.6..-12.4) is at Z 6.2-6.7 and slopes down toward the back door.

### Integration notes

- **The procedural south neighbour way/324870284 overlaps this model.** Its OSM north edge is at v -11.43 to -11.36,
  but the lidar and Street View put the real wall at v -12.5. The 1 m overlap covers our house's south strip and the
  porch stair (v -12.30..-11.15). The neighbour's procedural roof (h 2.2-2.6, Z ~8.0) would bury the stair. When
  integrating, trim that footprint to v -12.5, or check that the hero clips it.
- **The light-board sign colours.** "OAKLAND NAILS" is a light grey-green board with dark letters. The panel is
  `MAT_MetalGrey`, and the runtime default draws white letters. A `data/signs.json` style (dark `colour`) would
  match the real board. That is a shared file, so it is left to the integrate step.
- **The procedural south neighbour is now the hero `craig_410`.** Its roof block (coping Z 8.73) covers the south
  0.6 m of the 406 landing and reaches the first-floor door recess (REVIEW.md, high defect). The fix is in craig_410:
  widen its NE corner notch west to u 27.15 in our grid (our front skin is at u 27.2). Then walk up the stair to the door.
- **The verify misses are unchanged from the massing pass.** IoU (tolerant) went from 0.5609 to 0.5702, because the
  skins and the canopy fill cells. Roof median and p95 are the same (0.132 m, 0.606 m). `cells_model_only_beyond_1m`
  is still 2: the thin west yard wall (see the massing section). Export still needs `--accept-iou` with the
  massing pass's reason.
