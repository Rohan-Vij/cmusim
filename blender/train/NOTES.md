# Freight train: research notes and dimensions

What the train in `src/train/rollingStock.json` is based on. The glbs are built from that file by
`blender/train/build_train.py` (headless Blender), and the runtime pose math (`src/train/consist.ts`) reads the
same numbers.

## The line and what runs on it

- **The line.** CSX Transportation's P&W Subdivision runs through Junction Hollow beside the campus and through
  the Schenley Tunnel (also called the Neville Street or Pittsburgh Junction Railroad Tunnel): 2,872 ft (875 m),
  one track today (two originally), standard gauge, a brick-arched bore from 1884. CSX owns the line from
  Rankin to Bloomfield. At Bloomfield it meets Norfolk Southern's Pittsburgh Line, and the Allegheny Valley
  Railroad (AVR) owns the line beyond. The OSM ways (55103487 open cut, 11653664 tunnel) tag
  `operator=CSX Transportation`, and the tunnel way adds "currently owned by CSX, and leased by the Allegheny
  Valley Railroad".
  Sources: [Schenley Tunnel (Wikipedia)](https://en.wikipedia.org/wiki/Schenley_Tunnel),
  [P&W Subdivision (Wikipedia)](https://en.wikipedia.org/wiki/P%26W_Subdivision),
  [OSM way 11653664](https://www.openstreetmap.org/way/11653664).
- **Traffic today.** This is a branch, not CSX's through route. CSX's Pittsburgh through freight, intermodal
  included, uses the ex-Pittsburgh & Lake Erie line (the Pittsburgh Subdivision) along the Monongahela. B&O through
  trains moved to the P&LE line as early as 1934, which left the P&W to locals. Through the hollow, the regular
  users are Amtrak's *Floridian* (ex-*Capitol Limited*) and AVR locals between AVR's Glenwood Yard and the Norfolk
  Southern interchange. The AVR-06 job, for example, runs Glenwood to NS Island Avenue Yard with a pair of EMD
  SD60Ms, crossing the Allegheny on the 33rd Street bridge. CSX's own power does still appear. On 30 July 2025 CSX
  rail train W303, led by **EMD SD70MAC CSXT 4766**, backed into the Schenley Tunnel to drop rail. The
  photographer noted that the Floridian and "a few AVR locals" are the usual users.
  Sources: [RailPictures.Net 888464 (CSXT 4766 at the Schenley Tunnel, 2025)](https://www.railpictures.net/photo/888464),
  [RailPictures.Net 817548](https://www.railpictures.net/photo/817548) and
  [801121](https://www.railpictures.net/photo/801121) (AVR-06 with SD60Ms),
  [Allegheny Valley Railroad (Wikipedia)](https://en.wikipedia.org/wiki/Allegheny_Valley_Railroad_(1995)),
  [Pittsburgh Subdivision (Wikipedia)](https://en.wikipedia.org/wiki/Pittsburgh_Subdivision).
- **Commodities.** AVR is a feeder line. It moves customers' cars to CSX, NS, the Buffalo & Pittsburgh and the
  Wheeling & Lake Erie, and it transloads limestone and frac sand at Glenwood Yard. Pittsburgh industry adds steel
  and scrap, plastics and chemicals. Those are the usual manifest car types: mill gondolas, covered hoppers, tank
  cars and boxcars.
- **No double-stacks.** CSX's double-stack clearance work in Pittsburgh (National Gateway: 21 ft over the rail,
  including the J&L Tunnel, finished in 2013) was on the P&LE route, not on the P&W through Oakland. Nothing in
  the sources suggests that the 1884 single-track brick tunnel was ever raised. The highest equipment known to
  pass through it is the Superliner (16 ft 2 in), which ran on the *Capitol Limited* until 2024. So the consist
  stays at Plate C (15 ft 6 in) or below: no double-stacks, no autoracks, no Plate F high-cube boxcars.
  Sources: [CSX National Gateway / J&L Tunnel (PR Newswire)](https://prnewswire.com/news-releases/csx-jl-tunnel-project-earns-two-engineering-awards-247107771.html),
  [FHWA National Gateway brief](https://highways.dot.gov/sites/fhwa.dot.gov/files/Natl-Gateway-Brief.pdf).

**The consist.** Two CSX SD70MACs in the YN3 scheme (4766, the unit photographed at this tunnel, and 4732, from
CSX's 4701 to 4830 series), followed by a mixed manifest: a 50 ft Plate C boxcar, a coiled and insulated
general-service tank car, a 5161 cu ft three-bay covered hopper and a 52 ft 6 in mill gondola (`short`). The
`manifest` consist has two of each car type. The power is the railroad that owns the line, in its current scheme,
and the cars are the everyday types that interchange through Pittsburgh. AVR power would be the more common
sight in the hollow (see the open question at the end).

## Dimensions

Imperial figures are the published ones. Metric figures are what the models use. "est." marks a value that no
source gives directly. How each one was derived is stated in its row.

### EMD SD70MAC (CSX)

| | value | source |
|---|---|---|
| length over couplers | 74 ft 0 in = 22.555 m | [thedieselshop.us SD70MAC](https://www.thedieselshop.us/Data%20EMD%20SD70MAC.HTML), [american-rails.com](https://www.american-rails.com/sd70.html) |
| truck centres | 50 ft 4 in = 15.342 m | Alaska Railroad SD70MAC fact sheet (via search). Consistent with the SD70's 48 ft 8 in bolsters on a frame 1 ft 8 in shorter ([Conrail SD70 data](https://conrailphotos.thecrhs.org/conrail-info/sd70-technical-information)). thedieselshop lists 46 ft 7 in, which leaves an end overhang longer than an SD40-2's, so it was not used |
| truck | EMD HTCR radial, wheelbase 13 ft 7 in. The pivot is 15.75 in outside the middle axle, so the axles sit at +1.67 / −0.40 / −2.47 m from the pivot | thedieselshop, [trainiax HTCR drawing notes](https://trainiax.net/medim-emd-sd70ace.php) |
| wheels | 42 in = 1.067 m | thedieselshop, Conrail SD70 data |
| height | 15 ft 7.5 in (cab, fans) = 4.763 m; hood 14 ft 8.5 in = 4.484 m | thedieselshop |
| width | cab 10 ft 3 in = 3.124 m; frame the same; long hood 2.06 m (est., between walkways) | thedieselshop |
| walkway / underframe top | 72.5 in = 1.842 m | trainiax |
| coupler centre | 34.5 in = 0.876 m | trainiax |
| fuel tank | 22 ft 10 in long (about 5,000 gal) | search summary (Phase 1a tank length), thedieselshop "Fuel Oil 5000" |

Paint: CSX YN3. The long hood, frame and pilots are dark blue, with a large yellow "CSX" on the hood. The nose,
cab front and cab sides are yellow, and the road number is in blue on the cab side. The top of the short hood and
the end walkways are black. Safety rails are yellow, and the frame sill carries yellow reflective strips. Number
boards are black on white. The YN3 layout and the black short-hood top follow photo captions and modellers'
descriptions ([railpictures.net](https://railpictures.net/photo/780476/),
[Trains forum](https://forum.trains.com/t/csx-yn3-paint/140001)). The colours are matched by eye, not by paint
chip.

### Cars

All four ride on 100 to 110 ton three-piece trucks: 36 in (0.914 m) wheels, 5 ft 10 in (1.778 m) wheelbase,
couplers 34.5 in over the rail.

| car | length over couplers | truck centres | height | width | source |
|---|---|---|---|---|---|
| TrinityRail 5161 cu ft covered hopper (3 bays, trough hatch 24 in x 47 ft 8 in, three 30 x 30 in outlets) | 60 ft 0.5 in = 18.301 m (over strikers 57 ft 5 in) | 45 ft 9 in = 13.945 m | 15 ft 6 in = 4.724 m | 10 ft 8 in = 3.251 m | [TrinityRail 5161](https://www.trinityrail.com/railcars/covered-hoppers/5161-cubic-foot-covered-hopper-2/) |
| TrinityRail 25,498 gal general-service tank car, coiled and insulated, DOT-117J100W | 59 ft 3.25 in = 18.065 m | 45 ft 8.75 in = 13.938 m | 4.66 m (est.: the tank bottom at 1.17 m, a 3.06 m jacket, then the fittings housing) | 3.2 m (est.) | [TrinityRail 25,498 gal](https://www.trinityrail.com/railcars/tank-cars/25498-gallon-general-service-coiled-and-insulated-tank-car) |
| TrinityRail 52 ft 6 in mill gondola (GB-52): inside 52 ft 6 in x 9 ft 6 in x 5 ft 6 in | 57 ft 8 in = 17.577 m | 43 ft 0 in = 13.106 m (est.) | 2.92 m (est.: floor 1.12 m + 5 ft 6 in + the top chord) | 3.2 m (est.) | [TrinityRail GB-52](https://www.trinityrail.com/?p=5245) |
| 50 ft Plate C boxcar, 10 ft sliding door | 57 ft 11 in = 17.653 m (est.: 55 ft 5 in exterior length + 2 x 15 in to the pulling faces) | 42 ft 0 in = 12.802 m (est.) | 4.60 m (Plate C limit 15 ft 6 in) | 10 ft 7 in = 3.226 m | [CSX equipment table (via search)](https://www.csx.com/index.cfm/customers/resources/equipment/railroad-equipment), [GATX 50 ft 70 t boxcar (Plate C)](https://www.gatx.com/products/50-standard-70t-boxcars/) |

Two figures are derived rather than published. Tank size: 25,498 gal (96.5 m³) over about a 15.8 m tank with
2:1 ellipsoidal heads gives a 2.83 m inside diameter. Four inches of insulation and the jacket make that a
3.06 m outside diameter. Estimated truck centres: the published cars put the pivot about 1.78 m inside the
striker (5161: 57 ft 5 in over strikers against 45 ft 9 in centres). The gondola and the boxcar use the same
overhang, rounded to a whole inch.

Liveries: CSXT boxcar red for the boxcar and the gondola (oxide brown for the gondola), light grey with black
stencils for the covered hopper, and a black jacket with white TILX (Trinity Industries Leasing) marks for the tank
car. Reporting marks follow the AAR layout: the mark and number near the left of each side, and capacity data
(CAPY, LD LMT, LT WT) as smaller stencils. The tank car also carries the DOT-117J100W stencil and its shell
capacity. Car numbers are plausible and do not belong to any specific real car.

## Lettering

All lettering is real font glyphs: Liberation Sans Bold (SIL Open Font License, metric-compatible with Helvetica
and Arial, the faces of freight stencils). Blender converts the glyph outlines (`FONT` curves) to meshes and lays
them 4 to 6 mm off the surface. Nothing is drawn with line strokes, and no texture is traced from a photo.
`build_train.py` finds the font in the usual Windows and Linux folders, or takes `--font <ttf>`.

## Model facts (`build_train.py` output)

| glb | triangles drawn (body + 1 number + glass + lamps + 2 trucks + wheelsets + 2 couplers) | size (meshopt) |
|---|---|---|
| `public/models/train/train_sd70mac.glb` | 8,450 | 72 kB |
| `public/models/train/train_boxcar.glb` | 9,754 | 113 kB |
| `public/models/train/train_tank.glb` | 7,646 | 85 kB |
| `public/models/train/train_hopper.glb` | 8,922 | 92 kB |
| `public/models/train/train_gondola.glb` | 8,012 | 101 kB |

Node contract: see the docstring at the top of `build_train.py`. The origin is at top-of-rail height, midway
between the truck pivots, and the front (the SD70MAC's cab) points to −Z in three.js.

## Rebuild

```
"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe" -b --factory-startup --python blender/train/build_train.py
for f in public/models/train/*.glb; do npx gltf-transform meshopt "$f" "$f"; done
```
`--only sd70mac,tank` builds a subset. `--render <dir>` writes EEVEE check renders (hold a render-lock slot:
`node scripts/render-lock.mjs acquire <label>` ... `release <label>`). `--blend <dir>` saves the scenes.

## Open questions

- AVR power (SD60Ms, SD40-2s and GP40s in Carload Express paint) is the everyday sight in the hollow. CSX power
  is the occasional one. An AVR SD60M would be a second locomotive type, built with the same kit.
- The tunnel's real clearance profile is not published. The Plate C limit is an inference from the line's traffic.
