# CMU Sim architecture

CMU Sim is a 1:1 walkable recreation of Carnegie Mellon's campus in three.js (r187, TypeScript, Vite).
Geometry comes from OpenStreetMap and USGS 2024 lidar. A few "hero" buildings are hand-built in Blender,
and the landscaping is authored as JSON specs.

This file is the contract between modules and between the agents that work on them. When code and this
file disagree, fix one of them. `node scripts/check-architecture.mjs` (`npm run check:arch`) fails when a
`src/**/*.ts` module is missing from this file, when a path written here does not exist, or when a path is
still listed under "Planned" after it has landed. It is part of the integration gate.

## Layers

```
authoring  ─────────▶  pipeline  ─────────────▶  runtime  ─────────────▶  shell
Blender .blend files    pipeline/*.py              src/ (three.js scene)      index.html, src/main.ts,
data/heroes/*.json      scripts/model-pack.mjs     reads public/data/*,       src/ui, src/perf
data/landscape/*.json   → public/data/*.json/bin   public/models/*.glb        (loading, URL flags,
data/overrides.json     → public/models/*.glb                                  bench, window.cmusim)
```

- **Authoring** is the only hand-edited input. Hero buildings: one `blender/<slug>.blend` (git-ignored) per
  building, with re-runnable scripts in `blender/reference/<slug>/` and one manifest in `data/heroes/`.
  Landscaping: one spec per area in `data/landscape/`. Procedural building fixes go in `data/overrides.json`.
  Street sidewalk widths and tree lawns per street side: `data/sidewalks.json`.
  Campus walk corrections (OSM ways' widths, materials, shapes, removals, added walks and aprons, stairs and ramps
  outside the landscaped areas): `data/campus_paths.json`.
  Steam plumes (stack positions) go in `data/plumes.json` (read by `src/landscape/plume.ts`).
  The railway in Junction Hollow (track centre lines, the Schenley Tunnel's south portal, level crossings) goes in
  `data/railway.json`.
  Bridge lighting (the Pausch Bridge's LED screen) goes in `data/bridge_lights.json`; deck ends that land on a hero
  (a deck stub, a facade) are placed in `data/bridge_joins.json`.
  Parking lots (which lots get cars, their stall layout, occupancy, measured rows, garage roof decks): `data/parking.json`.
  Raw downloads (OSM, lidar) live in `data/raw` (git-ignored; `npm run data:fetch`).
- **Pipeline** turns authoring plus raw data into static files. `pipeline/build_all.py` (`npm run data`) runs
  `pipeline/build_buildings.py`, `pipeline/build_ground.py`,
  `pipeline/build_trees.py`, `pipeline/build_landscape.py`, `pipeline/build_canopy.py` (after the landscape: it reads the
  final trees), `pipeline/build_terrain.py` (after the ground and landscape, whose paving it evens, see "Even ground";
  the steps before it read the raw lidar raster, not `terrain.bin`), `pipeline/build_bridges.py` (after the landscape: it reads the painted ground at the deck ends, and it
  cuts the `streets.json` kerbs inside the deck footprints; `build_ground.py` already draws no kerb, and so no sidewalk
  band, across a carriageway where it runs onto a bridge), `pipeline/build_railway.py` (after the bridges: heights from
  the terrain, level crossings from the `streets.json` roads, the decks over the line from `bridges.json`) and
  `pipeline/build_parking.py` (last: it reads the final
  trees, landscape, ground and streets; it writes the stall lines as the generated spec
  `data/landscape/parking_lots.json` and re-runs `pipeline/build_landscape.py` when that changes). Shared modules:
  `pipeline/config.py` (frame, paths; `CMUSIM_RAW` points a worktree at the main checkout's raw data),
  `pipeline/osm.py`, `pipeline/rasters.py`, `pipeline/sidewalks.py`, `pipeline/campus_paths.py`,
  `pipeline/lidar_points.py`, `pipeline/roofs.py`, `pipeline/tree_trunks.py` (called by `build_landscape.py`: moves
  trunks that stand on a walk, the road or a stair, see below). Downloads:
  `pipeline/fetch_osm.py`, `pipeline/fetch_lidar.py`. Tools: `pipeline/export_reference.py` (hero reference),
  `pipeline/landscape_context.py` (landscaping context packs and lat/lon ↔ local conversion).
  Outputs: `public/data/meta.json`, `public/data/terrain.bin`, `public/data/buildings.json`,
  `public/data/ground.json`, `public/data/streets.json`, `public/data/trees.json`,
  `public/data/landscape.json`, `public/data/bridges.json`, `public/data/railway.json`, `public/data/canopy.json`,
  `public/data/parked_cars.json`, plus `data/qa_report.md`. Generated files are
  committed only by the step that owns them (see "Integration checklist").
- **Runtime** (`src/`) builds the scene from those files. Each module owns one kind of content and talks to
  the others through `src/env.ts`, `window` events and `userData` flags (the frozen contracts below).
- **Shell**: `index.html`, `src/main.ts` (boot order, render loop, `window.cmusim` test API),
  `src/ui/loading.ts`, `src/perf/`, `src/style.css` and `src/ui/theme.css`.

## Even ground

The 1 m lidar surface is noisy under paving: walls, banks and building edges bleed into the walks beside them.
`pipeline/condition_terrain.py` (called by `pipeline/build_terrain.py` after `data/terrain_patches.json`) corrects it
once, in the data, so everything that samples `terrain.heightAt()` moves together and nothing costs more at run time.
One least-squares fit takes short waves (under about 16 m) out of walks and roads along their centre lines, gives walks a
small cross slope, keeps squares gently planar, sets a walk 0.14 m over the gutter at a full kerb and ramps it about 1:12
at a dropped one, and fades out over the lawn. A height moves at most 0.15 m; more (0.5 m, 1 m beside a building or on a
bank) only for a recorded reason, which the build log counts. Held: stairs, ramps, bridge decks and their landings, the railway, water, the
buggy course's roadway and authored terrain patches (inside their `blend`). Anchored: doors, stair ends, and the ground where hero
models stand on it. `pipeline/ground_model.py` is the shared model of what is painted where;
`pipeline/audit_walks.py` measures the result (bumps, cross slope, steps, kerb heights; `--compare old.bin`).

## Coordinate frame

One local frame everywhere: a transverse-Mercator projection centred on the Tepper Quad lawn
(40.4450 N, 79.9455 W), in metres. The origin never moves. The area of interest (AOI) is a rectangle given as a
centre + half-extents in `pipeline/config.py` (`AOI_CENTER`, `AOI_HALF`): today x −600…+720, y −780…+280, the main
campus from Forbes Ave and the Morewood/Fifth residence halls down to Hunt Library, CFA and Margaret Morrison,
west along Fifth Ave past the SEI and the Mellon Institute, east past Gesling Stadium and the Hill dorms to the houses on Beeler St, and south into Schenley Park around Flagstaff Hill far enough to hold
the whole buggy course (Schenley Dr bottoms out at y −705; `data/race/NOTES.md`). The terrain grid adds
`rasters.PAD` (40 m) on every side. Lidar comes from USGS tiles 17TNE588476, 17TNE588477, 17TNE589476, 17TNE589477, 17TNE590476 and
17TNE590477 (`fetch_lidar.py` downloads the tiles the AOI touches). AOI-dependent
caches live in `data/raw/<AOI tag>/` (`config.RAW_AOI`), so checkouts on different AOIs share one `data/raw`.
Lidar tree ids are kept stable across runs and AOI changes by `data/tree_ids.json` (landscape specs refer to them).
A lidar tree's x, y is the crown's highest point, not its trunk. After the spec edits `build_landscape.py` runs
`pipeline/tree_trunks.py`, which moves a trunk standing on walk or road paving, a stair or ramp, or at a door to a tree
grate in reach, the nearest unpaved ground (3 m, then 5 m) or a kerb tree pit (a `mulch` surface of area `tree_pits`),
keeping the crown top in `top` and the method in `trunk`; spec-added trees stay put. A last pass takes every trunk,
added ones too, out of where cars drive (carriageways, crosswalks, painted road, service lanes): up to 14 m to clear
ground or a pit, else the tree goes. `build_landscape.py` fails if one is left, and
`src/landscape/tests/treesOffRoad.test.mjs` checks the built data, parking bays included. `pipeline/audit_streets.py`
lists the trunks still in the way of walks.
Last, `pipeline/walk_scraps.py` paves what is left bare between two pavings or between a walk and its kerb (specs drawn for
an older kerb or stopping at their area's edge), like the walk beside it: surfaces `walk_scraps:<n>` under every spec
surface. Run on its own it counts what is left. `pipeline/audit_joins.py` lists where walks, kerbs and crosswalks do not line up
(walks offset or ending half against each other, ends short of a walk, crosswalks short of or beside their walk, kerbs
across a walk): `--core` for the campus, `--near x y r` for one place.

| Where | Axes |
|---|---|
| pipeline, JSON data, Blender, URL params | x = east, y = north, z = NAVD88 − 272 m (`ELEV_OFFSET`) |
| three.js | X = east, Y = up, Z = −north, so local (x, y, z) → three (x, z, −y) |
| glTF from Blender | Blender's Y-up export maps exactly onto the three.js frame: no transform on load |

Headings are compass degrees (0 = north, 90 = east, clockwise). Pattern angles in landscape specs are
degrees CCW from east. `alt` in URLs is metres above the ground.

## Runtime module map

Shell and data
- `src/main.ts`: boot order (data → terrain → landscape → bridges → railway → models → buildings → collider → shader
  compile), render loop, `window.cmusim`.
- `src/data.ts`: types for `public/data/*` and the loaders (terrain heights from `public/data/terrain.u16d.bin`,
  written by `scripts/quantize-terrain.mjs`; `public/data/terrain.bin` is the float fallback).
- `src/app/places.ts`: named places from `public/data/places.json` (default spawn, `?place=<name>`, bench
  segments); `resolveStart()` gives the start pose, which also decides which heroes load LOD0 eagerly.
- `src/env.ts`: shared environment state (`env`, `envUniforms`). Written only by `src/atmosphere/`, read by
  render and content modules.
- `src/ui/loading.ts`: terminal-style loading and pause screen. Its font comes from the `@fontsource/vt323` dependency.
- `src/ui/minimap.ts`: corner minimap (bottom-left, above the HUD) and the full-screen campus map (key M), its own chunk
  (`void import('./ui/minimap').then((m) => m.installMinimap(api))`). Drawn from our data: footprints (heroes in CMU red),
  roads, paths, lawns, landscape surfaces, bridges, a lidar hillshade and the AOI boundary. Each class is one Path2D,
  rendered once into an offscreen canvas in idle slices after load; per frame it blits around the player and draws the
  markers (player arrow, other players from a `PlayersSource`, landmark labels), skipping frames where nothing moved.
  North-up or rotate-with-player (stored locally); `=` / `-` zoom; on a touch screen the full map pans with one finger and
  pinch-zooms with two, and opening it pushes a history entry so the back gesture closes it. Styles: the `/* minimap */`
  section of `src/style.css`.
  `setCourse(MapCourse | null)` overlays a course (line + start / finish / next marks): mode 'race' on both maps,
  'faint' as a dashed line on the full map only (race mode sets it, `src/race/session.ts`).
- `src/ui/panels.ts`: registry of open UI panels that take the mouse (weather T, race lobby R, full map M, feedback G). While any is open, a pointer unlock is not a pause (main.ts keeps the pause screen hidden); when the last closes, main.ts re-locks the pointer.
- `src/ui/theme.css`: the in-game UI theme, imported first by `src/style.css`. Design tokens taken from the minimap and full
  map (`--ui-font` VT323, `--ui-bg` near-black red panel, `--ui-line` CMU red hairline, `--ui-key` / `--ui-dim` / `--ui-hot`
  phosphor reds, radii, shadow, button states, a white-on-red focus ring) and the shared classes `.ui-panel` (`.solid`),
  `.ui-toast`, `.ui-btn` (`.on`, `.primary`), `.ui-label`, `.ui-title`, `.ui-chip`, `.ui-kbd`. Every in-game panel uses
  them (HUD, weather, race HUD and lobby, feedback, debug, perf, buggy prompts, the Fence palette); module CSS only
  places things. `--ui-mm-top` / `--ui-mm-side` give the minimap's footprint (bottom-left) so bottom and left UI stays
  clear of it. The loading / pause screen keeps its own terminal palette.
- `src/app/staleChunks.ts`: imported second by `src/main.ts`. After a deploy, a tab opened on the previous build still asks
  for that build's lazy chunks, which are gone; on Vite's `vite:preloadError` the page reloads once (a sessionStorage
  stamp stops a second reload within a minute, so a chunk that is really missing still shows its error). Built sites only.
- `src/app/contextLoss.ts`: when the browser takes the graphics context away, a short message and a reload where the player
  was (`?x= &y= ...`), once the context is back or after 5 s, never in a hidden tab, at most once a minute: much of the
  scene's CPU data is let go after upload, so three cannot restore it.
- `src/app/buildMode.ts`: the build environment (`BUILD_ENV`: production | dev | local, `DEV_TOOLS`, `DEFAULT_SERVER`;
  `vite.config.ts` defines them from `VITE_CMUSIM_ENV` / `--mode prod|dev`). Imported first by `src/main.ts`: in production
  it drops the developer URL flags (`?bench`, `?stress`, `?debug`, `?cinematic`, `?server`...) before anything reads them
  and silences `console.log/info/debug`; in dev it adds the DEV badge. `src/main.ts` gates the backquote debug view and
  the feedback tool on `DEV_TOOLS`, `src/app/social.ts` the `?server=` override. docs/DEPLOY.md has the table.
- `src/app/social.ts`: the people layer of the shell, its own chunk (with the avatar): `startSocial()` (called by
  `src/main.ts` after the spawn, before the warm-up) preloads the student, builds the `LocalAvatar` on the `Player`
  (third person by default, V toggles), starts multiplayer when a server is configured (`createAvatar` for remote
  players, the local clip as the sent animation, the costume from the name) and forwards name changes to the tag and
  the server. Per frame `social.update(dt, !benchDriving)` after `player.update(dt)`; `cmusim.teleport()` calls
  `social.teleported()`. `cmusim.avatar`, `cmusim.net` and `cmusim.players` (the minimap's `PlayersSource`) expose it.
- `src/app/sound.ts`: sound, as the shell sees it. The AudioContext is made inside the click that enters (autoplay rules), then
  `src/audio/index.ts` is fetched; nothing before, and nothing while muted. Key U, resume after an interruption, suspended in a
  hidden tab, on the pause screen and when muted. `cmusim.sound.handle.stats()` gives ms, voices and what is playing.
- `src/audio/settings.ts`: volume and mute (localStorage `cmusim:sound`), shared by the weather panel, the touch menu and key U;
  the only audio code in the main chunk. `src/audio/credits.ts`: the panel's credits list, from `public/licenses/sounds.json`.
- Sound (its own chunk). `src/audio/world.ts` reads the systems and never writes to them: the avatar's gait phase (`Avatar.gait`,
  `gaitPhase`) for steps on `terrain.ground.classAt()`, `NpcPart.walkers` / `near` for people's steps and the murmur, the traffic's
  cars, `trainLine`, buggies, birds, `env`. Steps and events run every frame, moving things at 20 Hz, beds and birds at 5 Hz.
  `src/audio/raceCar.ts` is the electric race car: motor layers (power, power off, inverter) by speed and load, road, brakes, tyres by grip and
  weather, one-shots for getting in and out, flaps, kerbs and crashes; the nearest three other players' cars from their speed and velocity alone.
  `src/audio/engine.ts` is the mixer: 24 fixed voices (lowpass, gain, stereo pan) handed out by loudness, one volume, one limiter.
  `src/audio/logic.ts` holds the decisions (surfaces, footfalls, falloff, Doppler, seasons, voice pool, loop crossfade) with no
  Web Audio in it. `src/audio/sounds.ts` lists the sounds; `src/audio/bank.ts` readies each on first use, from the recordings in
  `public/audio/sounds.bin` (index `src/audio/pack.json`; both written by `scripts/sound-pack.mjs` from `data/sounds.json`) or from
  `src/audio/synth.ts` in `src/audio/synth.worker.ts`. A sound with neither stays silent.
  `internetArchive` in `data/sounds.json` allows the Internet Archive files; to take them all out, set it to false and run
  `node scripts/sound-pack.mjs` (it needs no originals for that): those sounds are then made in code.
  Checks: `node --test "src/audio/tests/*.test.mjs"`, `src/audio/tests/mix.browser.mjs` (offline renders: levels, clipping, CPU),
  `src/audio/tests/app.browser.mjs` (the real app).
- `src/app/play.ts`: the play layer of the shell (Phase D2), its own chunk: `startPlay()` (called by `src/main.ts`
  after `startSocial()`, before the warm-up) loads the swing, vehicles, Fence, race and parked-car chunks in parallel and wires them
  onto the controller, the avatar and multiplayer: the swing's mode trigger (not while flying, with the spray can out or
  the race lobby open), the avatar's mode clip and camera hints, feature animation ids for other players
  (`social.setSendAnim` / `addAnimDecoder`: the swing anchor `w<9 base-36>`, `drive-<variant>`, `spray-<rrggbb>`; remote
  avatars playing it get the can and mist through `social.onRemoteAvatar` and `fence.tool.remote()`), the spray can's
  holder (the local avatar's hand in third person, the view in first person), the remote webs, the race
  buggy adapter (real buggies on the grid: `held` through the countdown, the hill pushers as `pushForce`) and the
  cinematic's real actors (`app.cinematicActors`). On touch devices it also installs the touch controls
  (`src/ui/touch/index.ts`) before returning, so their virtual pointer lock is in place when the loader offers to enter.
  Per frame `play.update(dt)` after `social.update()`. `cmusim.play`,
  `cmusim.swing`, `cmusim.buggies`, `cmusim.fence`, `cmusim.race`. Key map: `docs/CONTROLS.md`.
- `src/app/idle.ts`: sit and watch, the always-loaded part (main chunk): the idle clock (capture-phase passive listeners
  that store the last keyboard / mouse / wheel / touch time, one comparison per frame in `frameStart()`), the N key, the
  `> idle [ sit and watch: on ]` line on the loading / pause screen (localStorage `cmusim:idle`) and `?idle=<s>` (default
  60, 0: no automatic start). `installIdle()` is called by `src/main.ts` with `eligible()` (overlay hidden, pointer held,
  no `panels` entry, walking: not flying, swinging, driving, racing or painting, not `?cinematic` / `?bench`) and
  `settled()` (grounded, still). The tour is `src/idle/index.ts`, its own chunk (with `src/idle/idle.css`), loaded on the
  first start: `createTour()` → `Tour` (`cmusim.idle.tour`: `start`, `stop`, `seek(id, t, hold)`, `validate()`). The
  player, the avatar and multiplayer keep running on the player's camera pose (`restoreFrame()` before
  `player.update()`), and `frame()` after `play.update()` places the tour camera for the streaming (`land.update`, the
  hero LODs, the terrain LODs, all keyed to the camera) and the render, so the heading other players see and the rig
  never change and the exit restores the exact camera, view (first person is switched to third for the tour, so a
  shot near the player shows the head) and pointer lock (never released). While active, window capture listeners eat
  every input; the first non-repeat key, button, tap, wheel or 8 px of mouse travel ends it, and the rest of that gesture
  (key repeats, mouseup, click, compat mouse, trackpad momentum) is eaten for 400 ms, then the listeners go. Shots:
  `data/idle_tour.json` (aerial / orbit / street / lawn, bundled), resolved and baked by `src/idle/shots.ts` (pure: the
  cinematic's `src/cinematic/path.ts` splines and easing and `resolvePoint()` from `src/cinematic/shots.ts`, baked at
  30 Hz per shot into one shared table, so a frame interpolates without allocating), shuffled with no repeats and
  alternating kinds, a dip to black between shots, the caption and a fading hint in the `--ui-font`. Each shot's and the
  next shot's hero LOD0s are streamed ahead with `HeroManager.setFocus()`. Checks: `scripts/idle-tour.mjs` (data) and
  `cmusim.idle.tour.validate()` (the real colliders).
- `src/ui/nameEntry.ts`: the optional player name prompt on the loading / enter screen (`installNameEntry()`,
  localStorage `cmusim:name`, ≤ 20 characters, sanitized); its CSS is the `/* avatar */` section of `src/style.css`. Its
  `> look [ wardrobe ]` line opens the wardrobe.
- `src/ui/wardrobe.ts`: the wardrobe (character customization), its own chunk (JS and `src/ui/wardrobe.css`), opened
  by I in the world (`src/app/social.ts`), the loader's look line and the touch menu. A turntable preview in a small
  renderer of its own (plain material, studio lights: it works on the loading screen), categories (body, face, hair, top, bottoms, shoes,
  extras) of style chips, colour / tartan swatches and sliders, RANDOM (somebody the crowd could have made:
  `src/avatar/random.ts`), UNDO (Ctrl+Z) and RESET. Each change is stored (localStorage `cmusim:costume`) and announced with
  the `cmusim:costume` event, which `social.ts` applies to the local avatar and sends to the server (paced: the server
  rate-limits costumes with names). While open the game gets no keys or mouse; in the world it is a `panels` entry.
- `src/ui/touch/index.ts`: on-screen controls for phones and tablets, its own chunk (JS and `src/ui/touch/touch.css`),
  imported by `src/app/play.ts` only on a coarse primary pointer (`?touch` forces it, `?touch=off` leaves it out), so
  desktop never loads it. `installTouch()` swaps `player.controls` lock / unlock for a virtual lock (same `isLocked` and
  'lock' / 'unlock' events, no pointer lock, which phones don't have), so the loader's tap enters and the panels release
  and retake it as on desktop; the controls hide while anything holds it. Input goes through the existing path: buttons
  dispatch the keys (on `document.body`) and mouse buttons (on the canvas) the keyboard and mouse would, the thumbstick
  writes `KeyboardInput.stick`, a drag on the right turns the camera as PointerLockControls does, a pinch zooms the
  third-person rig. Layout per mode (walk, fly, swing, drive, race, spray) from `player.modeId`, `fly`, the race's
  `exitLock` and the spray can; a menu for the rest. Spray mode: SPRAY (hold, drag to aim at half speed), COLOUR (the
  Fence panel as a tray of 44 px swatches and nozzles), DONE; a finger put down on the Fence paints where it touches
  (`tool.aimNdc`, no camera turn), and a reticle ring projected from the tool's hit shows where paint lands. Under
  `html.touch` its CSS also reflows the HUD (no key strip, minimap top-left, bottom-centre race and buggy HUD above the
  thumbs in portrait, 44 px targets in the lobby, weather panel and full map, whose bar wraps instead of scrolling
  sideways so close stays on screen, safe-area insets). `cmusim.play.touch` exposes it. `src/ui/touch/stick.ts`: the floating
  thumbstick (dead zone, run past the ring, steering-only axis). Test: `node src/ui/tests/touch.browser.mjs --port <p>`.
- `src/debug.ts`: height-source debug view (key `` ` ``, `?debug`). Its own chunk, loaded on first use
  (`cmusim.debug` is null until then; `cmusim.loadDebug()`).

Terrain, buildings, models
- `src/terrain.ts`: lidar heightfield and `heightAt()` (full-resolution triangles). 128 m tiles, each a `TerrainLOD`
  with 1 / 2 / 4 m levels picked by camera distance to the tile bounds (`TERRAIN_LOD` per preset); coarse levels
  carry skirts against cracks.
- `src/buildings.ts`: procedural buildings without a hand-built model, merged per 64 m cell (`buildings:<i>,<j>`,
  a building goes to the cell of its footprint centre), grouped in 256 m `BuildingBlock`s that draw as one mesh
  (same GPU buffers) when the whole block is beyond `BUILDING_FAR` per preset. The parent `buildings` mesh views the
  same vertex arrays for the whole campus; it is the collision/picking source and sits on a layer no camera draws.
- `src/models.ts`: `loadModels(buildings, spawn)`, the entry point that hands every building with a `model` to
  the hero manager (`heroManager()`).
- `src/heroes/manager.ts`, `src/heroes/proxies.ts`, `src/heroes/materialLibrary.ts`, `src/heroes/conventions.ts`:
  hero streaming, LODs, shared materials and the glb conventions (see "Hero runtime").
- `src/heroes/packFormat.ts`, `src/heroes/bake.ts`, `src/heroes/pack.ts`, `src/virtual.d.ts`: the hero pack, what the
  manager builds from a glb baked at build time by `scripts/vite-hero-pack.mjs` (see "Hero runtime").
- `src/heroes/surfaceAge.ts`: how weathered each hero's masonry is, 0 (new) .. 1 (a century of soot), packed with the
  masonry code in `cmRM.z` and read by `cmWallWeather` (`src/render/shaderchunks.ts`). Walls use it, and slabs their wear
  (`gUsedSlab`), in cinema only: on high the two cost 0.6 ms from the air. The strips read it at every level that has them. A new hero older or newer than an
  ordinary building gets a line there. `src/heroes/ledges.ts` (build only) finds the wall under sills and ledges with
  rays; the strips go into the LOD0 pack file (~11 bytes each) and `src/render/streaks.ts` draws them as one multiplied
  mesh per near hero (gone past 85 m, off at low). The dev server has no pack, so no strips.
- `src/physics/colliders.ts`, `src/physics/bvhWorker.ts`: `ColliderSet`, one BVH per source, built off the
  main thread (see "Hero runtime").
- `src/bridges.ts`: bridge decks, parapets and piers from `public/data/bridges.json`, its own chunk (`src/main.ts`
  imports it alongside the data and awaits it before building the decks). A deck with `lights` loads
  `src/bridgeLights.ts` (its own chunk; `buildBridges().ready`, awaited before the collider is built).
  Deck ends (`ends`: ground | deck | building | edge, from `pipeline/build_bridges.py`): a ground end has been run out
  along its approach to where the terrain meets the deck's line (a deck that stopped short of its abutment left a
  cliff), eased into the approach's grade over its last 6 m, and dives 0.6 m past the landing just under the ground.
  Each cross-profile column (`xk`, 0.75 m) lands on its own, so the stations there carry a row of heights across the
  deck (right edge to left) that follows the ground's own cross shape: the walker and the buggies meet no step at the
  seam. Parapets, kerbs and paint stop at the landing (`land` m from the end); up to the abutment (`abut`) the sides go
  down into the ground as wing walls and a face closes the space under the deck. A road deck takes the approach
  carriageway's position and width (and reaches out to sidewalk decks mapped clear of it); the approaches' lane lines
  (`streets.json` and landscape markings) carry across it (`paint`, offsets at each end); sidewalk and bike decks beside
  it follow its profile edge to edge; an approach sidewalk no deck carries becomes a `walks` band, with `kerb` strips on
  the carriageway edges. A building end is placed by `data/bridge_joins.json` (`at`, `z`, `grade`, `tuck`: the Pausch
  Bridge into the Gates facade and onto the Purnell hero's deck stub, the footbridges into the Bellefield Boiler Plant
  and onto the ANSYS walkway); an edge end is clipped where the way leaves the terrain grid, and a ground end whose
  approach never comes up to the deck (stairs the sim does not model) is `closed` by a barrier. The join audit is
  `scripts/bridge-joins.mjs` (data, `npm run check:bridges`) and `scripts/bridge-joins.browser.mjs` (in the app).
- `src/railway.ts`: the railway from `public/data/railway.json`, its own chunk (`src/main.ts` imports it alongside the
  data; it fetches its own file): ballast (crest, tie band, shoulders draped to the terrain) and track (ties every
  0.5 m, rails with head, web and foot at the gauge, timber panels flush with the heads in a level crossing, a
  turnout's long ties where a branch runs within reach of its parent) as 64 m tile meshes (`railway:ballast:i,j`, draw
  class `far`; `railway:track:i,j`, `detail`; none casts a shadow), and the Schenley Tunnel's south portal
  (`railway:portal`, one mesh that casts): a coursed stone headwall with a projecting ring of voussoirs and a coping.
  The bore runs the whole Schenley Tunnel on the map: a lined vault (walls on the jambs, a semicircular crown, a floor
  under the ballast) swept along the main track from the face to its end at the map's north edge (`portal.depth`,
  286 m; on the headwall's axis through the wall, onto the track's curve within `BORE_BLEND` m), as 64 m tile meshes
  (`railway:bore:i,j`, `far`, no shadows) closed by a black cap. Its vertex colours, and the track's inside it, fade
  from daylight at the face to a faint `BORE_FLOOR`. The terrain over the first metres is raised by the
  `schenley_portal_*` patches in `data/terrain_patches.json` (further in the cover grows to about 18 m; the pipeline
  reports the minimum), and the one-cell step up to it inside the opening is cut out of the ground by
  `Terrain.cut()` (`src/terrainHole.ts`). The bore is walkable: the collider proxy (source `'railway'`) is the
  headwall round the opening and the vault's walls, crown and end (no floor), and `Terrain.underground` is set to the
  bore's volume, so `terrain.heightAt(x, y, z)` given a height inside the bore answers its bed instead of the hill
  above. The player's motor and CharacterWorld (ground, terrain normal, the ray march), the modes' `ctx.heightAt`, the
  swing's ground checks and the third-person camera's `groundY` all pass their height; callers without one still see
  the surface.
- `src/bridgeLights.ts`: the Randy Pausch Memorial Bridge's LED lighting. Its spec is `data/bridge_lights.json`, keyed
  by OSM id, which `pipeline/build_bridges.py` copies into the deck as `lights` (`--lights-only` re-attaches it without
  the lidar). `screen` is the south rail's aluminium screen (side, `from` / `to` m along the path, `bottom` / `top` m
  from the deck surface, `depth`, `cavity` length and RGB `elements` per cavity). The screen is merged into the deck
  mesh, so it adds no draw and is part of the deck's collider. The light is one additive mesh per lit deck
  (`bridges:<k>:lights`, one program `cm-bridge-lights`, no shadow): glow on both screen faces, colour washes on the
  deck, the soffit and the pier tops, and the white pedestrian strip on the other rail (`pedestrian`). Colour comes
  from the fragment shader. Patterns (`patterns`, default `pattern`) are uniforms: `colour` gives a solid colour,
  `wave` (m) a rainbow travelling along the span once per `period` s, and `period` alone cycles the whole bridge
  through the spectrum. The clock is the sim clock (`envUniforms.uTime`) anchored to UTC at the first lit frame, so
  every player sees the same colours. The lights fade on with `uNight` and are hidden by day. They are not in the lamp
  pool, because a pooled light is warm white and would bake a ground pool on the hollow 13 m below. Switch patterns
  with `?bridgelights=<name>|off` or the window event `'cmusim:bridge-lights'` (detail: the name).
- `src/player.ts`: first-person controller (`Player`), walk and fly built in, other movement modes plug in. Implements
  `PlayerStateSource` (`getState()`), `registerMode(mode)` / `setMode(id | null)`, `addModeTrigger(fn)` (asked every
  frame while walking or flying, before the physics: the swing button), `activeMode` / `modeId` / `modeOwnsCamera`,
  scripted input (`setInput()`, for tests and camera paths) and `driveCamera` (false while another rig places the
  camera). A mode with `ownsCamera` (the buggy) places the camera itself; leaving it levels the camera on the heading. The physics is
  `src/player/motor.ts` (`Motor`, its own chunk, loaded at construction; `player.ready`): acceleration and braking,
  Shift sprint, C / Ctrl crouch, buffered jump with coyote time, 0.36 m step-up and snap-down (camera eased over
  steps), 50° slope limit on meshes (60° on terrain) with sliding, ceilings and wedges, a terrain rise taller than a
  step within one substep blocking like a wall (walking and flying: lidar cliffs under building edges), a landing dip
  and a light head bob (`?nobob` turns it off), keyboard input (only while the pointer is locked; `requireLock` false
  for synthetic-key tests) and the movement-mode context. Until it loads the player stands on the terrain.
- `src/player/state.ts`: `PlayerState` / `PlayerStateSource`, the shared pose (feet, velocity, heading, pitch, grounded,
  mode, speed) that the avatar, minimap and multiplayer read. `src/player/modes.ts`: `MovementMode`, `ModeContext`
  (raycast, swept `collideCapsule`, `heightAt`; optional `ownsCamera`), `ModeTrigger` and `ModeInput`. `src/player/input.ts`: keyboard and mouse → `ModeInput`, plus the analog `stick` the
  touch controls write (added to the keys).
- `src/physics/capsule.ts`: `CharacterWorld`, swept capsule collision against the `ColliderSet`, the terrain and tree
  trunks (part of the motor chunk). Moves are split into substeps of at most half the body radius, so nothing tunnels at any speed; walking uses a
  capsule lifted by the step height (lower things are climbed by the ground probe). `src/physics/trunks.ts`: tree trunks
  as cylinders in an 8 m hash (`TrunkSet`), loaded from `public/data/trees.json` when the collider is set.

Landscape (`src/landscape.ts` builds the group and owns per-frame updates)
- `src/groundcover.ts`: ground class map (4096² RGBA8 over the whole terrain, ≈0.24 m/px: slot, pattern angle, exact
  distance to the nearest class edge and the slot across it) and the procedural ground shader, which rebuilds a
  signed distance per pixel for anti-aliased edges at any angle (soil gaps at lawn edges, seams between pavings).
  The distances come only from edges that really draw a boundary (the feature's class on exactly one side), and out
  to `G_CRISP` (1.1 m pixel footprint) flat slot colours with that exact edge replace the filtered colour map, so walk
  and lawn edges stay straight and sharp in the middle distance and from the air at every preset. Grass tufts next
  to paving stay inside the lawn (`gEdgeM`), and up close a lawn's edge is ragged: the soil gap opens and closes and the
  grass creeps a few cm over the paving. The material holds no `discard`: one
  would turn off early depth rejection for all the ground hidden behind buildings.
- `src/terrainHole.ts`: `cutHole()` splits a terrain tile's triangles along a box and leaves the inside out (the
  railway's tunnel opening, `Terrain.cut()`, before the first frame).
- `src/landscape/grass.ts`: GPU grass tuft ring around the camera (radius and tufts per cell by preset). The vertex shader
  places every tuft (a crown of six blades) by itself and sets its height, width, hue, dry blades, clover and flower heads,
  and its wear along walks (`gLawnWear` on G of the canopy map: the share of walked paving around, `pavedMap()` in
  `src/groundRaster.ts`; class flags `lawn` / `walk`). A blade pixel reads no noise (`CM_BLADE`). Outward, tufts drop out one
  by one, the rest widen and take the lawn's plain colour, so the ring has no visible edge.
- `src/landscape/lawn.ts`: what the lawn's ground and its tufts share, pure (tests: `src/landscape/tests/`): the grass tone and
  wear GLSL, the tuft geometry, and the rasters of the two close-up tiles (mown turf from above, hedge leaves; mean light
  fixed, so their mips keep the tone). `src/landscape/closeup.ts`: those tiles as textures, drawn in the ground worker, from
  medium up; low never samples them.
- `src/landscape/hedges.ts`: hedges, one clipped-box sweep each (`lines:hedge`: caster and collider; baked leaves on its face
  from medium up, `LS_HEDGE` in foliage.ts, no sway), and `HedgeLeaves`: sprigs of real leaves on the faces within 12 m of
  the camera, one instanced draw packed as the camera moves, with the plants' `LS_FAR` program. None at low.
- `src/landscape/plants.ts`: instanced shrubs, perennials and flowers per bed, in 64 m cells (C3). At low / medium it
  draws lite geometry, merges far cells into one mesh and culls small plants sooner (`PLANT_QUALITY`). Beyond
  `PLANT_QUALITY.thin` beds thin smoothly by plant: some shrink away, the rest grow to keep the cover (`LS_FAR` in foliage.ts).
- `src/landscape/trees.ts`: what each tree is (species, archetype, season, matrix) and the archetype shapes, plus string
  lights on trees with `lights` (one `trees:lights` Points draw for all of them, fading in with `uNight`).
  `src/landscape/season.ts`: phenology.
- `src/landscape/treeField.ts` (its own chunk, `TREE_QUALITY`): draws every tree in about twenty calls. Trees nearer than
  `lod2` are packed as the camera moves into one InstancedMesh per part (leafy / thinned / conifer crown, trunk + limbs, finer
  branches, tertiary twigs, twig haze), nearest cell first, in view only; archetypes share a draw because the vertex shader
  pulls shapes from texture rows (`src/landscape/treeMaterials.ts`, attribute `aTree` = leaf density, row). Levels
  switch per tree and never pop: twigs narrow away, crowns morph to the impostor's ellipsoid, impostors dither in under
  the 3D tree. Shadow casters (layer 3) are packed per cascade tile, with
  the trees in its frustum and within lod2 + fade + the tile's slack, only when that tile is rebuilt (C2, self-packing casters); branches cast as flat strips facing the sun.
  Pulled geometry must keep a `normal` attribute (three goes FLAT_SHADED without one).
- `src/landscape/impostors.ts`: tree impostor cards (a ray-cast ellipsoid crown and a trunk on two camera-facing
  cards, one static instanced draw per 512 m block, never casting; the shader drops trees nearer than `lod2`), plus
  `skipNearVegetation()` and
  `setVegetationFlight()` (hooked to `player.fly` in `src/main.ts`): below ultra the plant scatter and the grass
  ring are skipped while the camera is > 25 m above the terrain or flying > 4 m up. Low has no plants or grass ring.
- `src/landscape/foliage.ts`: shared foliage shading (leaf breakup, wind sway, bare twigs; the tree crowns turn the
  twig network off with `twigs: false`, shrubs keep it).
- `src/landscape/bareTrees.ts`: leaf-off deciduous trees (`aLeaf` < `BARE_LEAF` in trees.ts) as data for the tree field: the
  secondaries (the leafy wood's twigs plus one more per blob) and short upward-curving tertiary twigs as wood segments,
  lighter and greyer toward the tips, and the twig haze shell round the leaf blobs (alpha-blended, both sides, densest
  through the middle, gone within a few metres of the camera, streaked radially). Fine branches stay round under the
  tree's non-uniform scale and narrow away below ~0.4 px (`uBarePx`) instead of aliasing; the tertiary twigs never cast.
  Marcescent oaks keep their thinned crown on top.
- `src/landscape/treeLow.ts`: cheap trees and near-only tree shadows at low, its own chunk (`src/landscape.ts`
  imports it after the tree field; `src/main.ts` awaits `land.ready` before freezing and the warm-up). At low near
  trees are solid crowns, packed by the tree field: `src/landscape/solidTrees.ts` builds one opaque ~140-triangle hull per
  crown form (the silhouette of the form's LOD0 leaf blobs) with its trunk, or a few solid branch strokes for leaf-off
  trees, one program (`cm-tree-solid`: baked vertex AO × the seasonal instance colour, per-instance bark `aBark` where
  `aTrunk` = 1), no discard, one InstancedMesh per kind; impostors take their solid look (`uImpSolid`).
  `src/landscape/canopy.ts` loads `public/data/canopy.json` (built by `pipeline/build_canopy.py` from the lidar canopy height
  model: closed canopy at least 25 m from any path, road or building) and draws each wood as one lumpy shell with seasonal
  colour and a fake-AO skirt; the trees under a shell leave the solid crowns and the impostors.
  `src/landscape/treeShadows.ts` (`TreeShadows`): at low the field's casters are hidden; trees within 60 m
  of the camera cast through shadow-only proxies on layer 3 (refilled as the camera moves), every other tree gets a soft
  ground blob pushed away from the sun, fading with sun elevation and intensity (one instanced draw for the whole map,
  a C3 exception like the string lights).
- `src/groundRaster.ts`, `src/landscape/contactRaster.ts`: the class map's and the contact shadows' rasters, without three.js.
  `src/groundWorker.ts` runs them in `src/ground.worker.ts` (or here without workers) while the scene is built:
  `GroundMap.ready` before anything reads `classAt()`. `src/heightGrid.ts`: the height lookup they share with `Terrain`.
- `src/landscape/wear.ts`: wear of roads and lots as data, free per pixel: asphalt patches and utility cuts as ground
  features (`GroundFeature.onto`: painted last, dropped unless whole on asphalt) and oil / tyre marks in the contact texture.
  A wear term must keep the mean colour and fade to it: `src/render/tests/aged.test.mjs` runs the GLSL in Node and checks.
- `src/landscape/contact.ts`: contact shadows on every preset, drawn by the ground shader (no draw, no program).
  `bakeContactShadows()` (once, from `src/main.ts` when the hero models are in) rasterises soft darkening into the
  ground map's R8 contact texture (`GroundMap.contactTex`, 4096 texels across the terrain): a ~1.6 m wall-foot strip
  along the footprints of the procedural buildings and along the ground edges of each hero's collision proxy (OSM
  outlines can be metres off a hand-built facade), narrower bands both sides of landscape walls, planter edges and hedges, an
  oriented blob under site furniture (benches, bins, bollards, planters, tables, shelters, shrubs ...) and a ring round
  each trunk. Eased to 0.65 on presets where GTAO also darkens those corners. `ContactBodies` gives the six moving
  bodies nearest the camera (the player, other players, buggies) a soft disc through `uGOcc` each frame, fading as
  they leave the ground; parked cars keep their own blob meshes (`src/parking`).
- `src/landscape/birds.ts` (`installBirds`, from `src/main.ts` once the collider exists): a small flock (1-9) or a
  single bird crossing high over the player every 25-70 s by day, and up to four groups of pigeons perched on flat
  roof edges within ~130 m (footprint edges, the roof found by a ray down the collider) that take off when the camera
  comes within 15 m, circle and settle again. Three InstancedMeshes (body, wings, perched) on the site objects' shared
  'hard' material with instanceColor, so no program of their own; the wings are rigid instances flapped on the CPU
  (matrices only, no allocation per frame). `userData.dynamic`, never cast.
- `src/landscape/objects.ts`: about 75 low-poly site-object types (monuments, lights, street furniture, play and garden
  structures), instanced per type. Lamps carry `userData.lampHeads` and `lampKind`.
- `src/landscape/banners.ts`: campus banners (`banner` objects: on lamp posts, projecting from walls or flat on facades),
  its own chunk, requested when `objects.ts` loads. `objects.ts` instances the brackets (and the post a banner brings
  where the data has no lamp) through `bannerKit`; the fabric is one instanced draw per 64 m cell for all designs (a
  procedural canvas atlas: colour fields, a generated tartan, canvas text), swaying with `uWind` in the vertex shader
  and glowing at night from the nearest lamp head. Placements and sources: `docs/BANNERS.md`.
- `src/landscape/flags.ts`: flag cloth on `flagpole` objects (`flag`: `us` default, `none`, or a plain `#rrggbb`), its
  own chunk, requested when `objects.ts` loads (which instances the pole). The US flag is drawn on a canvas; all flags
  in a 64 m cell are one instanced draw (one program) behind a `far` TileLOD. The vertex shader builds the cloth
  (droop arc, travelling waves growing toward the fly, finite-difference normals, DoubleSide) and turns it downwind
  from `env.wind`, smoothed and integrated into a wave clock on the CPU from the meshes' `onBeforeRender` (so it
  only runs while a flag is drawn); beyond 150 m a flag holds still. Casts through an instanced depth material
  within the pole shadow distance.
- `src/landscape/plume.ts`: steam plumes from stacks (the Bellefield Boiler Plant's "Cloud Factory"), its own chunk,
  requested by `src/landscape.ts` with the low tree module so the warm-up compiles it. Placement is `data/plumes.json`
  (hand-authored, bundled into the chunk): per stack `x`, `y` (local m), `z` the lip (terrain frame), `r` the outer radius
  at the lip, `rate` 0..1 and the measurement it came from. It is measured from the lidar, never read from a model, so
  it sits right on the procedural building and on a hero alike. One `plume` mesh: up to 80 / 150 / 220 / 260 puffs per
  stack (low / medium / high / ultra), camera-facing instanced quads sorted back to front on the CPU, one draw and one
  program (`cm-steam-plume`), no shadow, static bounds over the plume's whole reach (culled off screen, and then its
  per-frame work in `onBeforeRender` doesn't run either). Each puff is a pure function of the plume clock (the sim
  clock while it runs at wall speed, so clients agree; real seconds while it is frozen or scaled) and the low-passed
  wind: no `Math.random`. Weather: visible life and density follow the air's saturation deficit (`env.temperatureC`,
  humidity guessed from `env.weather`, `env.visibility` and the night), strong wind lays it over and dilutes it; lit by
  the scene's sun / moon, sky and ground colours and fogged like the rest. `?plume=0` leaves it out.
- `src/landscape/lines.ts`: walls, fences (metal, picket, chain-link, split-rail, lattice screens through the
  chain-link cut-out material with a slat texture), gabion walls, gates between piers, rails, curbs.
  `src/landscape/structures.ts`: stairs and ramps (one mesh per
  64 m tile, drawn out to the `detail` distance like curbs and rails; their colliders always stay).
- `src/landscape/farPaint.ts`: the same paint from the air. The worn paint tiles stop at 75 m on every
  preset; from there one mesh for the whole map (`streets:far`) draws every line. Its vertex shader grows a strip by a
  pixel, its fragment shader uses the share of the pixel the paint covers (width, ends, dashes, zebra bars) as alpha
  over the lit road, so lines get fainter with height instead of breaking up; lines on roads count as at least
  `ROAD_PX` wide. It fades in before the tiles end, and vertices are lifted over the coarse terrain levels
  (`Terrain.coarseRise`). Bridge decks use it for their paint at every distance (`bridges:paint`).
  Its shader stays on the lean shading tier on every preset (`fixShadingDetail`).
- `src/landscape/streets.ts`: lane paint, crosswalks, curbs, manholes and drains draped on the terrain; spec markings add
  hatched buffers / fills (stripes clipped to the polygon or following a band), painted kerbs (a thin skin over the
  kerb face and top) and symbols (bike, sharrow, lane arrows) as paint strips and triangles in the same tiles. Curbs are
  continuous runs (`CurbRun`: optional `closed`, `drops` at crosswalks and driveways, `soft` where a tree lawn is
  behind the kerb: a short steep back instead of the slope up to a sidewalk) with flared ramps.
- Street paint of `streets.json` comes from `pipeline/road_paint.py` (called by `build_ground.py`): lines stop at the crossing
  street, meet across way joints and at the ends of hand-placed lines; one stop bar per approach; arrows from OSM `turn:lanes`.
  Its `section()` gives the NPC lanes the same lane edges (`npc_lanes.py`). Red bus lanes are a spec's `bus_lanes`
  (`pipeline/bus_lanes.py`), a two-way bikeway is a road override (`bikeway`). `pipeline/audit_markings.py` checks the paint,
  and the NPC lanes against it, by numbers: run it after a rebuild (`--list`, `--near x y r`).
- Street sidewalks are ground classes, not meshes: `pipeline/sidewalks.py` (called by `build_ground.py`) walks every
  kerb run in 1 m stations, matches each to its street and side, and lays a band of that side's width behind its
  tree lawn (`data/sidewalks.json`, imagery-checked per street; presence from OSM sidewalk ways and tags), paved
  through driveways, short gaps and corner returns, with crosswalk landings. It replaces the OSM sidewalk ways it
  covers and cuts paths back to its edge. Each straight stretch carries the kerb direction, and the `sidewalk` /
  `path` classes are scored square across every 1.5 m (`src/groundcover.ts`), so the joints follow the walk. Kerbs
  next to hand-landscaped surfaces are left to the spec. streets.json `sidewalks` lists the bands.
- Campus walks are ground classes too: `pipeline/campus_paths.py` (called by `build_ground.py`) turns the OSM footways,
  paths, cycleways and stairs plus `data/campus_paths.json` (per-way width, material, reshaped or removed ways, added
  walks, paved aprons) into one strip network: free ends snapped onto the walk they meet, same-width chains merged,
  straightened and buffered with flat ends and mitred bends, a straight-edged hub where strip ends meet, each straight
  stretch carrying its own joint angle. The class follows the OSM `surface` (`path` scored concrete, `asphalt`,
  pavers, `granite`, `dirt`...). Natural ground (OSM lawns, woods) is extended under the paving next to it so no
  sliver or second edge sits beside a walk's edge. `build_landscape.py` adds the file's `steps` / `ramps` and a 3D
  flight for every OSM steps way outside the landscaped areas (`flights()`: stair count from `step_count` or the
  lidar rise, shared over the straight runs) to landscape.json as area `campus_paths`.
- `src/landscape/util.ts`: shared geometry helpers (rings, hashing, ground sampling, 64 m tiling).

Rendering
- `src/render/pipeline.ts`: `RenderPipeline`, which owns the lights, cascaded sun shadows, IBL, the post chain
  (GTAO, bloom, output, grade, SMAA/FXAA/MSAA), quality presets and pooled lamp lights.
- `src/render/quality.ts`: the quality tables (C1). `src/render/environment.ts`: sky PMREM environment.
- `src/render/qualityAuto.ts`: the Graphics picker's rules, pure (tests: `src/render/tests/qualityAuto.test.mjs`): the start
  preset's precedence (`?quality=` > saved choice > Auto, capped by the session's step-down), `StepDown`, Auto's
  step-down state machine, and the measured Auto (`AUTO`, its one table of numbers; `nextPreset`). `src/render/qualityControl.ts`: its runtime, `graphics` (also `window.cmusim.graphics`): the
  saved choice, live switching through `RenderPipeline.setQuality` with an applying state, the per-frame step-down,
  the toast, `?slowframes=` / `?autostep=`. The pickers are the weather panel's Graphics row (`src/atmosphere/ui.ts`)
  and the touch menu's GRAPHICS (`src/ui/touch/index.ts`).
- `src/render/deviceFit.ts`: what a preset becomes on a lesser device: shadow tiles that fit `MAX_TEXTURE_SIZE`, half-float
  or 8-bit scene targets (and no AO or MSAA) without `EXT_color_buffer_float`.
- `src/render/framePacer.ts`: `FramePacer`: `src/main.ts` leaves a screen refresh out while over 150 ms of work
  waits for the GPU (a fast GPU never gets there, whatever the screen's rate). Without it a slow GPU let the page queue up to a second or two of frames, then stand still.
- `src/render/compileGate.ts`: `CompileGate`, draws a stand-in while a program still compiles; `dryFrame.on` marks a frame that is only noted.
- `src/render/materials.ts`: the material factory (`finalizeMaterial`, `facadeMaterial`, `upgradeModelMaterial`).
  `src/render/shaderchunks.ts`: the injected GLSL. `src/render/grade.ts`: the display grade pass.
  Shader rules: point lights loop only at night (`gatedLampLights`); a texture read inside a branch takes an explicit
  LOD or gradient (`textureLod` / `textureGrad`), or the D3D compiler flattens the branch.
- Bounced light (`docs/BOUNCE_LIGHT.md`): `public/data/bounce.bin`, a baked grid of how much sky each place sees and what its
  surroundings throw back, relit by the live sun and weather. `src/render/bounce.ts`: `BounceLighting` (`pipeline.bounce`), its own
  chunk, imported after the first frames: load, slice uploads, the blend for the sun's direction, the fade-in, the per-frame
  uniforms; `src/render/bounce.worker.ts` and `src/render/bounceLoad.ts` fetch and unpack the file.
  `src/render/bounceChunk.ts`: `CM_BOUNCE`, the shader chunks (medium and up; two texture units on walls and paving, none on the terrain). Without three.js, shared with
  the bake: `src/render/bounceGrid.ts` (grid, file format, lookups) and `src/render/bounceLight.ts` (gains from the
  weather). `?bounce=off` leaves it out. Tests: `src/render/tests/bounce.test.mjs`, with `src/render/tests/bounceShader.ts`.
- `src/render/groundNoise.ts`: three tiling mipmapped noise textures (built on first use) and the GLSL taps the
  ground shader reads instead of procedural noise at high and up. The terrain draws after the other opaque meshes
  (`TERRAIN_ORDER` in `src/terrain.ts`), so what buildings and trees cover is never shaded.
  The grass tufts (`src/landscape/grass.ts`) read the same textures, per vertex: a blade must share the tone of the lawn under it.
- `src/render/archLighting.ts`: night lighting for hero buildings (lit glazing, facade uplights; `lightPoints`).
  `src/render/archGrid.ts`: which of a hero's uplights reach a wall pixel (a 16 x 16 grid in the hero's row of the data texture).
- `src/render/lampField.ts`: the light of every lamp by type (`LAMP_KINDS`), stopped by buildings and baked once into a two-layer
  texture; `src/render/lampChunk.ts`: the shader that reads it, and the lenses that switch on with their lamp.
- `src/render/headlights.ts`: the race cars' low beam, per pixel in every finalized material (`CM_HEADLIGHTS`, after the street lamps) and per
  drop or flake in `src/atmosphere/precip.ts`: the `HEAD_MAX` lit cars nearest the camera, no light objects or shadow maps; with none lit
  it is one comparison with a uniform (`uHeadN`). `headlights.update()` runs once a frame, from `BuggySystem.update`.
- `src/render/lightHours.ts`: which rooms are lit at which hour, by building use; sports lights' hours.
- `src/render/doorLights.ts` (+ `doorLights.json`, written by `scripts/door-lights.mjs`): a light at every entrance.
- `src/render/lamps.ts`: `LampRegistry`. `src/render/shadowPolicy.ts`: `ShadowPolicy` (C2).
  `src/render/shadowCascades.ts`: `ShadowCascades`, the cached sun shadow of every preset but cinema (static casters in two
  tiles redrawn a few casters per frame, moving casters over them every frame; C2); its own chunk, loaded at startup.
  `src/render/shadowReceiver.ts`: the shader side, patched into three's `ShaderChunk` before anything compiles.
  `src/render/gpuTier.ts`: the default preset per GPU (see "Rendering services").
- `src/render/sceneCull.ts`: `SceneCull` (`pipeline.cull`, `?cull=0` turns it off), flat pre-culled scene walks over the
  frozen roots. `src/render/drawBatch.ts`: `DrawBatch`, static meshes that share a material drawn as one multi-draw
  (see "Rendering services"). `src/render/depthFirst.ts`: depth-only twins of near building meshes, drawn first.
- `src/render/rearView.ts`: `rearView`, the camera of the race car's mirror and who asks about it: the traffic keeps what it `sees` drawn, the tree
  field draws its cards for all trees in that pass (`hooks`). `RenderPipeline.glance(camera, target, small)` renders such an extra view.
- `src/render/leanChain.ts`: `LeanChain`, the post chain of low, medium and high (`lean: true`): the scene in
  R11F_G11F_B10F, half-size AO, bloom from quarter size, one full-screen pass (AO, bloom, ACES, sRGB, grade, dither) and
  SMAA (its weights pass masked by depth to the pixels on an edge) / FXAA. On medium AO fades out with the
  height over the terrain (`aoHeight`, `pipeline.groundAt`) and bloom only runs at night (`bloomNight`). From the air by day
  SMAA's last pass also takes out far specks (`speck`): ledges and mullions thinner than a pixel, which show as dots. `src/render/postPasses.ts`: its parts (`HalfAO`, `QuarterBloom`, the display GLSL). Ultra, cinema and
  `?cinematic` keep the classic composer chain.
- `src/render/postExtras.ts`: SMAA and GTAO, a chunk the pipeline imports dynamically at startup (low uses
  neither); a chain built before it arrives stands in FXAA and no AO, and `warmup()` / `setQuality()` wait for it.
- `src/render/cinema.ts`: the video-only `cinema` tier's look, its own chunk, imported only when the pipeline is asked
  for 'cinema' (`?quality=cinema`, or the cinematic capture's quality). It patches the sky (`setSkyCinema`, with
  `src/atmosphere/cinemaClouds.ts`) and the materials (CM_DETAIL 3 through `cmCinema` in `src/render/materials.ts`:
  weathering on facades and hard landscape, metals by material name or hero per-vertex metalness, coated glazing, a
  shadowed sun glint on smooth glass and metal), renders a reflection probe at the camera every
  frame (a cube of the real scene, PMREM at the environment's size) that is the specular IBL of smooth and metallic
  surfaces, and, with `pipeline.accumulate` on (the capture), averages `CINEMA.samples` sub-frames per render, each with
  a sub-pixel projection jitter and the sun moved across its disc (true penumbrae), all recomputed inside the frame.
- `src/render/text.ts`: sign text, its own chunk (`src/main.ts` fetches it alongside the data and passes it to
  `buildLandscape`; `loadModels` imports it too). One shared atlas and one alpha-tested material (one program) for the
  wording on landscape signs (`text` on sign-like objects; one merged mesh per 64 m cell and size class, named
  `sign-text`) and on hero `SIGN_<n>` panels (an overlay added to LOD0 through `HeroManager.addMeshHook`; text from
  glTF extras, else `data/signs.json`, whose `override` corrects glb wording without a re-export). Per-face draw
  distance, dithered out in the shader; no shadows. Faces use the ground-text fonts (`fontCss`: sans, serif, roman,
  athletic, ...); letters-only faces are cropped to their letters. The atlas (4096², R8, allocated once, never grown) holds only how much
  of a texel the letters and frame cover; colours are per vertex and the shader mixes them, so faces of any size and
  colour share the cell of their wording. New cells reach the GPU a few per frame. `npm run check:signs`
  (`scripts/sign-atlas.mjs`, `scripts/sign-atlas.page.ts`) draws every landscape and hero sign and fails when one doesn't
  fit: run it after adding signs. `effect` 'carved' (incised stone) or 'raised' (applied letters with a cast shadow)
  samples the same letters a little to the side, `tracking` is letter spacing; `glow` lights a face at night through a
  per-vertex flag scaled by `uNight` in the same program. A flat-lying panel (a ground plaque) takes text when its entry gives `up`.
- `src/render/groundText.ts`: painted lettering flat on the ground (spec `ground_text`: end-zone wordmarks, yard and
  lane numbers, road legends), in the sign-text chunk (`text.ts` re-exports `buildGroundText`). Letters are real font
  glyphs, never line markings: each distinct (font, character) is rasterized by the canvas and turned into a signed
  distance field in one R8 atlas (2048 wide, mipmapped), laid out with the font's own advances and kerning, so they
  stay sharp underfoot. One quad per glyph, draped on the terrain and merged per 64 m cell (`ground-text`, bounds
  LOD); one material and program (finalized as 'ground'), outlines from the same field, per-glyph draw distance
  dithered out in the shader, worn paint (`opacity`) as discarded flecks. No shadows cast.

Atmosphere (`src/atmosphere/index.ts`, `Atmosphere`, is the only writer of `env`)
- `src/atmosphere/sky.ts`: sky dome and the cloud raymarch. With `skyClouds` 'baked' (low, medium, high)
  the dome samples a cloud panorama (2048 × 512, high 3072 × 768; `SKY_TIERS`) the same march refreshes a band of
  rows per frame (two panoramas, cross-faded and shifted by wind drift); sun, moon, stars, haze and lightning stay
  per pixel. `cloudStats()`, `rebakeClouds()` (called on instant weather switches). `src/atmosphere/scatter.ts`: single scattering.
- `src/atmosphere/cinemaClouds.ts`: the cinema tier's dome patch (in the cinema chunk): volumetric clouds (the 2D noise
  footprint as a hull with a flat base and a domed top whose height follows the distance in from the footprint's edge,
  displaced by a 128³ Perlin-Worley texture and eroded by a 32³
  Worley one, both built on the CPU; a light march, multiple-scattering octaves and a two-lobe phase), jittered per
  sub-frame (`uCineSeed`), and softer cirrus.
- `src/atmosphere/astro.ts`: sun and moon positions. `src/atmosphere/weather.ts`: presets and Open-Meteo sync.
- `src/atmosphere/precip.ts`: rain and snow. `src/atmosphere/lightning.ts`: strikes.
- `src/atmosphere/noise.ts`: cloud noise texture, generated off the main thread by `src/atmosphere/noise.worker.ts`.
  `src/atmosphere/cloudShadow.ts`: cloud shadows for materials.
- `src/atmosphere/ui.ts`: weather panel (key T), its own chunk (`atmosphere.ui` is null until it arrives).

Characters
- `src/characters/crowd.ts`: `CrowdSystem`, the template for any character type (see "How to").
  `src/characters/geometry.ts`: placeholder pedestrians (two LODs). Today the crowd is created only by the
  perf chunk: `?crowd=N` (with or without `?stress`).
- `src/avatar/index.ts`: player avatars, the public surface (`createAvatar`, `preloadAvatar`, `LocalAvatar`,
  `ThirdPersonCamera`, `animFor`, costumes). `src/avatar/avatar.ts`: the CMU student
  (`public/models/characters/student.glb`, one skinned mesh, one vertex-coloured material, 19 bones), cloned
  per player with `SkeletonUtils`; the mesh holds every costume part (hair styles, tops, bottoms, hats, a Patiala Shahi
  pagh and a dumalla with the hair tied up under them, glasses: 27 parts, ~21k tris in all) sharing one set of vertex buffers, and an avatar draws one cached index buffer of its costume's parts
  (~4k tris for the default look, ~6k at most), so it stays one draw + one shadow draw;
  `src/avatar/costume.ts` (dependency-free) holds the options, palettes, tartans and the costume string (≤ 128 chars of
  [a-z0-9], tag + base-36 digit fields, the classic ones first and ≤ 24 chars, docs/WARDROBE.md; old `s<n>h<n>` strings still read; tests in `src/avatar/tests/costume.test.mjs`); `src/avatar/clips.ts` (`ClipPlayer`, a small clip blender used instead of
  `THREE.AnimationMixer`, which would put ~15 kB of three into the main chunk) cross-fades idle / walk / run / jump /
  fall / swing / drive from the `PlayerState`; per-vertex colour slots (skin, hair, top, accent, bottoms, shoes, hat) are
  painted in the vertex shader and the kilt's tartan woven in the fragment shader (per-avatar uniforms, one shared program); LOD:
  skinned within 60 m, the rigid ~260-tri figure of `src/avatar/lod.ts` (same material, so the costume colours; a turban swaps its head shape) to 200 m, culled beyond. The skinned mesh casts
  into cascade 0 within a per-preset distance (C2) and is `userData.dynamic` (C5); every level shows on
  `'cmusim:warmup'` so its programs compile in the loader. `src/avatar/camera.ts`: `ThirdPersonCamera`, the
  over-the-shoulder rig (scroll zoom 1.5–8 m, smooth follow, camera collision: five rays against the `ColliderSet`,
  snap in when blocked, ease out; a mode's look-ahead `lead` is cast from the body's own pivot first, so it never
  carries the boom through a wall; `extraCast` adds obstacles). `src/avatar/crowns.ts`: `CrownVolumes`, tree crowns
  as ellipsoids the swing camera keeps out of (`LocalAvatar.hintObstacles`, set by `src/app/play.ts`). `src/avatar/local.ts`: `LocalAvatar` (the local player's avatar + rig, V toggles
  first / third person, the first-person view collapses the head; its state is the `Player` itself).
  `LocalAvatar.animOverride` (a mode's finer clip) and `cameraHints` (the swing's fov kick, look-ahead lead and boom
  scale, eased) are set by `src/app/play.ts`. While `state.mode === 'drive'` an avatar shows only its name tag (the
  buggy draws the driver's helmet).
  `src/avatar/procedural.ts`: `MotionLayer`, per-avatar motion on top of the clips from its own position and velocity (lean into turns and acceleration, head/chest look, landing absorb, slope foot placement, idle variations; allocation-free; tests in `src/avatar/tests/motion.test.mjs`).
  Detailed looks (docs/WARDROBE.md): a costume with anything from the crowd's wardrobe is drawn by `src/avatar/wear.ts`, a chunk of its
  own with `public/models/characters/wardrobe.bin` (220 kB, cut from the crowd's file by `blender/characters/src/pack_wardrobe.mjs`), fetched when the
  first such costume is worn (the nearest classic look shows until then): one geometry per avatar on the same skinned mesh, still one draw + one
  shadow draw, the crowd's surface paint, half to a third of the triangles beyond 14 m; layers that cover each other share skin weights
  (`settle()`), so nothing comes through in the player's own moves. `src/avatar/wearLook.ts` (pure): a costume's parts and shader numbers.
  Tests: `src/avatar/tests/wear.test.mjs` (poses every clip on the CPU: `src/avatar/tests/wearRig.mjs`).
  `src/avatar/nameTag.ts`: depth-tested canvas sprite name tags, distance-scaled, hidden beyond 40 m.
  `src/avatar/types.ts`: `AvatarInstance`, the shared avatar interface (dependency-free, so `src/net` and the server's
  typecheck use it without the loaders). Built by `blender/characters/src/build_student.py` (headless Blender: mesh, rig, actions,
  turnaround renders) and packed by `blender/characters/src/pack_character.mjs` (meshopt; skinning survives).

Multiplayer (its own chunk, imported by `src/main.ts` only when a server is configured; see `docs/MULTIPLAYER.md`)
- `src/net/index.ts`: `startMultiplayer({url, scene, camera, source, createAvatar?})` → `{client, players, shared, view,
  update(dt), setName, teleported, dispose}`, and `serverUrl(params, envDefault)` (`?server=ws://…`, `?server=off`).
- `src/net/protocol.ts`: the wire protocol, limits, close codes, name / state validation. No imports: the Node server
  loads it directly. `src/net/nameFilter.ts`: `makeNameFilter(list)`, the display-name filter over `data/name_filter.json`
  (leetspeak, accents, look-alikes, separators, repeats; substring / whole-word / allow lists), no imports either: the
  server enforces it, the loader's name prompt (`src/ui/nameEntry.ts`) hints with it. `src/net/client.ts`: `NetClient` (connect, backoff reconnect, 15 Hz state send when changed,
  ping clock sync, offline mode, `deriveAnim`).
- `src/net/interp.ts`: `SnapshotBuffer`, per-player interpolation ≥ 100 ms behind the server clock (adaptive for sparse
  senders), extrapolation ≤ 250 ms, snap on teleports. `src/net/players.ts`: `RemotePlayers` (the `PlayersSource`).
- `src/net/types.ts`: `RemotePlayer`, `PlayersSource` (shared interface; `PlayerState` comes from `src/player/state.ts`).
  `src/net/avatarTypes.ts`: `AvatarFactory` (re-exports `AvatarInstance` from `src/avatar/types.ts`). `src/net/shared.ts`: `SharedStateClient` (shared interface) and `SharedState`, the client cache (also `id`, this player's stable `uid` from its session token, `connected`, and `onReject(key, code, req)` with `req` = the id `send()` returned).
- `src/net/view.ts`: `RemoteAvatars`, the `players` group (nearest 16 within 300 m drawn, avatar template shown on
  `'cmusim:warmup'` so joins compile nothing). `src/net/fallbackAvatar.ts`: placeholder person + name sprite behind the
  avatar interface (unused in the app, which passes `createAvatar`; the server tests use it).
- Server (`server/`, its own package with `ws`; `npm run server`, `npm run test:server`): `server/index.ts` (CLI),
  `server/src/server.ts` (HTTP + WebSocket, `/health`, per-IP and origin checks), `server/src/world.ts` (`World`: one
  room, validation, 15 Hz snapshots with distance tiers), `server/src/store.ts` (`SharedStore`: registered keys,
  `state.json` snapshot + append-only `events.jsonl`), `server/src/keys.ts` (every shared key: `counter:*`, `race` from `server/keys/race.mjs`, `fence` from
  `server/keys/fence.mjs` with its own files under `<data>/fence`, its PNG snapshot served at `/fence/atlas.png`, and
  strokes broadcast as deltas through a per-op `delta(op)`; `.d.mts` files type the two for the server's typecheck),
  `server/src/limits.ts` (`TokenBucket`), `server/src/admin.ts` (the operator API under `/admin/`, bearer
  `CMUSIM_ADMIN_TOKEN`: players, kick, bans, Fence rollback / repaint through `SharedStore.adminOp()`, backup files),
  `server/src/bans.ts` (`Bans`, `<data>/bans.json`), `server/src/backup.ts` (`BACKUP_FILES`, the daily copy to
  `<data>/backups/<day>/`). Tests in `server/test/`. Deployment (root `Dockerfile`, `fly.toml`, `fly.dev.toml`; the static
  site's `wrangler.jsonc`, `wrangler.dev.jsonc`, `public/_headers`) is in docs/DEPLOY.md.

Race (buggy Sweepstakes; its own chunk, `installRace()` before the warm-up)
- `src/race/index.ts`: `installRace(app, {shared, players, spawnBuggy, name})` → `{course, markers, guide, controller,
  update(dt), showLine(on), botTimeTrial()}`; the course comes from `data/race/course.json` (built by
  `data/race/build_course.py` from OSM ways + the DEM; sources in `data/race/NOTES.md`).
- `src/race/core.ts`: pure, dependency-free and Node-importable: `Course` (centre line, widths, sections, checkpoint
  gates, projection, gate crossing, start grid) and the race rules (`raceKey(course)` = the shared-state key
  `{initial, validate, apply, maxOpsPerSec, persist}`: lobby, countdown, server-stamped checkpoint timing, finish
  order, leaderboard, anti-cheat on skipped gates, impossible splits and off-course crossings).
  `server/keys/race.mjs` registers it on the multiplayer server; `server/keys/race.test.mjs` is its test.
- `src/race/physics.ts`: pure: `BuggySim` (stand-in gravity-roll buggy), the virtual pushers on the hills
  (`pusherForce(course, s, v, effort = 1, mul = 1)`; `pusherOn` is its rule without the speed cap: push sections,
  transition zones, the rollout) and `BotDriver` / `runBot` (deterministic test driver, always the default effort).
- `src/race/rhythm.ts`: pure: the stride rhythm. `StrideClock` (the pusher's footfalls, cadence from the speed; the
  drawn pusher's run clip is pinned to its `clipPhase`, `FOOTFALL_PHASE` measured on the glb) and `RhythmMeter` (W
  taps graded per footfall: perfect / good inside `RHYTHM.window`, off-beat, mash = off, miss; the grades ease the
  push `effort` between `RHYTHM.floor` and `RHYTHM.top`). `src/race/handoff.ts`: pure: the hand-off zones
  (`handoffZones`: course.json `transitions`, else `HANDOFF_ZONE` m centred on each hill-to-hill boundary; lane
  stagger), `gradeBeatHandoff` (the hand-off is a stride: a W tap on a beat whose footfall lands in the zone's green,
  graded by the tap's timing; `beatOffset` in rhythm.ts grades a tap at once), `HandoffTracker` (who has the bar,
  boost / tired push). W is one thing at a time: with a pusher on, the stride; without one, the racer's own shove
  (`driverPush`, under 15 mph; `BuggyHandle.shove`). `src/race/assist.ts`: pure: `SteerAssist`, the steering help
  while a pusher has the bar (holds the racer's line through the bends, pure pursuit; eases out for the free roll;
  `BuggyHandle.assist`, `DriveMode.assist`), and `assistSteer` (the help under the racer's own steering).
  `src/race/pushHud.ts`: the beat meter (the hand-off beat drawn green) and the hand-off prompt (bottom centre;
  canvases, no per-frame allocation).
  Tests: `node --test src/race/tests/rhythm.test.mjs`, `node src/race/tests/rhythm.browser.mjs --port 5173`.
- `src/race/pushers.ts`: `PusherCrew`, the drawn pushers behind the local racer's buggy: two `src/avatar` hoodie
  avatars (loaded lazily) that follow the push rule (`pusherOn`, the launch, the grid). Each hill has its own pusher;
  the next hill's waits short of its line, runs up alongside on the right and takes the bar as the old one lets go,
  drops back and peels off left; the Hill 3 pusher runs down to a buggy slowing in the rollout. Pose: the avatar's
  idle / walk / run clip at the buggy's speed, a lean through hips and spine, two-bone IK putting the hands on the
  push bar (`BuggyHandle.pushBar`), the body slid along the buggy so the arms reach. `framing` drives the chase
  camera's pushed view (`BuggyHandle.pushView` → `DriveMode.pushView`). The racer's part comes in the `CrewFrame`:
  the stride phase the pusher with the bar runs to (`Avatar.stride`), their form (deeper lean on a streak, stumbles
  on a run of misses), and at a hand-off zone who holds the bar (`holder`: the swap happens at the F press; a
  perfect grab is quick, a fumble slow; after a miss the old pusher carries on and the runner peels off right).
- `src/race/session.ts`: `RaceController`: lobby actions, start grid, countdown hold, checkpoint reporting, HUD,
  chase camera for the stand-in buggy, the pushers (`crew`) and the eased `pushView`, the racer's pushes (`rhythmMode`
  'play': W / F, or 'auto' with `?race-auto` / `setRhythm('auto')`: the default effort and automatic hand-offs, as for
  bots and remote racers), `botTimeTrial({ onStep, rhythm, until })`,
  `debugPlace(s, …)` (test hook). It also runs the
  racer's guidance, online and offline alike: a callout per phase change, the phase and next checkpoint in the HUD,
  the off-course / wrong-way warning (hysteresis; the pushers don't push a buggy pointed backwards), the guide
  below, and the course on the maps through `minimap.setCourse` (looked up as `window.cmusim.minimap`; a faint
  line on the full map outside races). `src/race/localShared.ts`: `LocalRaceStore`, the offline 'race' store (same
  rules, leaderboard in localStorage). `src/race/hud.ts`: lobby, HUD, splits, countdown, the callout banner and
  the warning (DOM; its CSS is injected from there and uses the `src/ui/theme.css` tokens).
- `src/race/street.ts`: `StreetRace`, the race car's race: a 4 km lap through Oakland and campus (`data/race/street_course.json`, built by
  `data/race/build_street_course.mjs` from the traffic's own lanes and turns) with the traffic left on the road. The rules, server timing and
  leaderboard are core.ts's under the key `street-race` (`limits` in the course file replace RACE's speed and time limits); lobby (tabs), countdown, banners and guide
  are shared with the buggy race; the panels while racing are `src/race/streetHud.ts` (leaderboard, time and splits, next turn), their numbers `src/race/gaps.ts` (pure). `BuggySystem.exitLock.car` marks it: own motor, traffic and its boxes stay, E puts the car back on the line.
  Traffic near the grid is cleared as it forms (`NpcPart.clear`); it is local to each player.
- `src/race/phases.ts`: pure: `racePhases(course)` (START = Hill 1 at the go signal, Hill 2, the free roll, the
  Chute's flagger, its turn-in (`chuteTurnIn`), the rollout from Window 0, Hills 3-5, the final push `FINAL_PUSH` m
  before the finish; all from the course data) and `PhaseTracker` (forward only, each phase once per run,
  `PHASE_HYSTERESIS` m past its boundary and only near the road). Tests: `node --test src/race/tests/phases.test.mjs`
  (Node), `node src/race/tests/guidance.browser.mjs --port 5173` (the real app on a dev server: a stepped bot time
  trial, the warnings, a two-client race).
- `src/race/guide.ts`: `buildGuide(course, ground)`: chevrons standing on the racing line 6-120 m ahead (~1 m
  tall and tilted, since the chase camera rides ~1 m up where flat paint is edge-on; instanced, draped, fading with distance, amber in hard bends, inside the kerb-free corridor) and the next checkpoint lit (posts, a bar
  and a floating arrow); one unlit transparent program compiled in the warm-up, hidden outside races (group
  `race-guide`).
- `src/race/markers.ts`: start / finish gantries with banners, painted lines (start, finish, the white lines of each
  hand-off zone), "HAND-OFF" lettered on the road in each zone (glyphs of `groundText.ts`), gate cones, Chute hay bales and barriers (group `race`; one instanced draw per
  64 m cell, shared landscape program).
  `src/race/dressing.ts` (`buildDressing`, called by markers.ts): the Raceday course furniture placed from course.json
  (hay bales, flex posts, the Hills 4-5 fence, stanchions, the gazebo, Jumbotrons, tents, ROAD CLOSED barricades).
  `src/race/mockBuggy.ts`: the stand-in buggy mesh and handle (only when no `spawnBuggy` is given; the app always
  passes the real one). `src/race/contracts.ts`: re-exports of the D1 interfaces plus the race's `SpawnBuggy` /
  `BuggyHandle` (implemented over `src/vehicles` by `src/app/play.ts`).

Vehicles (CMU buggies; `src/vehicles/index.ts` is its own chunk, imported by `src/app/play.ts`)
- `src/vehicles/index.ts`: `BuggySystem` / `createBuggySystem(opts)`. B puts the race car (`FREE_RIDE`) in front of the player; the race spawns buggies, E gets in
  and out, C switches the camera. Also `spawnBuggy(at, yaw, variant?)` (the race-mode API), `preload()` (glbs, plus a hidden
  instance for the loader warm-up), `update(dt)` and a `RemoteBuggies` for remote players in mode 'drive'. One `vehicles`
  group (`userData.dynamic`); it dispatches `'cmusim:scene-changed'` on adds and removes. Buggies are never in the ColliderSet.
- `src/vehicles/drive.ts`: `DriveMode`, the 'drive' MovementMode (push / brake / steer, low chase or driver's-eye camera,
  writes PlayerState; `ownsCamera`; `pushView` 0..1 pulls the chase camera back, up and to the left over a race
  pusher) and `exitPoint()`. `src/vehicles/contracts.ts`: re-exports of the D1 PlayerState /
  MovementMode / RemotePlayer interfaces and the `ModeHost` shape.
- `src/vehicles/physics.ts` also sweeps the buggy against the moving boxes (NPC vehicles, the train: `MovingBoxes.sweep`), except on a race's ride.
- `src/vehicles/physics.ts`: `BuggyBody`, gravity-only three-wheeler dynamics (Crr, aero drag, brake, low-speed push, steering lock
  fading with speed, grip and tipping limits, wheel-plane terrain following, belly scrape, airborne crests; `held` locks it on a
  race grid, `pushForce` is an external push for one step). Collisions are swept: probe rays into the
  ColliderSet, curb lines, tree trunks (the walker's `TrunkSet`, `src/physics/trunks.ts` `near()`) and other buggies as swept circles. `src/vehicles/curbs.ts`: `CurbIndex` (kerbs from streets.json block
  buggies from the road side; drops are open, and so is an `open` mask: `BuggySystem.openCurbs()` gets the race corridor,
  `Course.corridor(COURSE_KERB_FREE)` from `src/race/core.ts`, so no kerb lies across the Sweepstakes line). `src/vehicles/placement.ts`: spawn validation (rideable ground class or road,
  grade, clearance, line of sight, other buggies; aligns with the road).
  The race car's body rides on springs over the wheels' plane (`BuggySpec.ride`, `spring()`): the 1 m ground triangles crease at every metre, which stays in the
  wheels (`travel`, drawn by model.ts). The buggies have none: races are run on their rule.
- `src/vehicles/parked.ts`: pure: when an empty car goes away by itself (`BuggySystem.tidy`; `keep` on spawnBuggy exempts a race's).
- `src/vehicles/tyres.ts`: pure: the race car's grip (`BuggySpec.tyres`): each axle's slip angle and limit, shared by steering, power and brakes, weight transfer,
  handbrake and locked wheels. Friction is worked out from materials (brush model, less with sliding speed and load; `groundGrip()`: a dry and wet value for every
  class of `src/groundcover.ts`, snow, water that lifts the tyre with speed; reached through `BuggyWorld.gripAt`): derivation, sources and the named playability
  factors (`TyreSpec.help`, `SNOW_HELP`) in `docs/TYRES.md`. A new ground class needs a line in `GROUND_GRIP` (a test checks). Buggies have none and keep the simple rule in physics.ts,
  so races on them are unchanged. `src/vehicles/skids.ts`: tyre marks and smoke, for remote cars too; the squeal is in `src/audio/raceCar.ts`.
- `src/vehicles/raceCarLive.ts`: the race car's moving and lit parts on top of its glb (steering wheel and hands, dash canvas, headlights,
  tail and brake lights; five shared lamp materials); `src/vehicles/beam.ts`: where its headlights are, their direction, and how far they get in 16 directions
  (rays each frame against walls, parked cars and traffic) for `src/render/headlights.ts`; `src/vehicles/lampGlow.ts`: the glare of the lamps and the beam in rain, snow and fog; `src/vehicles/dash.ts`: its pure part (battery, readouts, when lamps are on).
  Active aero: `BuggyBody.flap` (1 flat, 0 grip, -1 air brake; `trim()`) changes drag and tyre load and turns the glb's FLAP_* nodes.
  `BuggyBody.braking` drives the brake light; a remote car's is read from how it slows, so nothing extra is sent.
- `src/vehicles/specs.ts`: variant specs derived from `src/vehicles/variants.json`, which `blender/vehicles/build_buggies.py`
  also reads (`blender/vehicles/NOTES.md`: sources and dimensions). `src/vehicles/model.ts`: loads
  `public/models/vehicles/buggy_<id>.glb` (BODY, WINDSHIELD, DRIVER, WHEEL_* nodes) with shared materials (2 programs), plus a procedural stand-in.
  `src/vehicles/remote.ts`: `RemoteBuggies` (variant from the sender's `drive-<variant>` animation id, else a hash of its id).
- Carnegie Mellon Racing's car: `RACECAR` in `specs.ts` (four wheels, own motor, grip, brake, cameras), model `buggy_racecar.glb` from the team's CAD by
  `blender/vehicles/build_racecar.py` + `pack_racecar.mjs`. The CAD itself stays out of the repository (`data/raw/cmr/`). `BUGGY_IDS` are the race's buggies, `VEHICLE_IDS` everything.
- `src/vehicles/mirror.ts`: `Mirror`, the race car's rear-view mirror (driver's view only): a small second render looking back, refreshed about
  15 times a second (every second or third frame), drawn over the finished frame through `pipeline.over`; its frame is `#car-mirror` (src/style.css).
- Tests: `node --test src/vehicles/tests/buggy.test.mjs` (deterministic physics, collisions, enter / exit, placement), and
  `src/vehicles/tests/inapp.probe.js`, a body for `scripts/probe.mjs` that runs the system in the real app.

Freight train (CSX on the P&W Subdivision through Junction Hollow; `src/train/index.ts` is its own chunk, loaded only when a
train is used: today the `?train` debug view; the track work will drive it)
- `src/train/consist.ts`: pure, type-only imports, Node-importable. `TrackLine(points)` (a centre line of [x, y, z] local
  metres at top of rail; arc length `s`, straight past both ends; `pointAt`, `tangentAt`, exact `chordBack` / `chordAhead`)
  and `poseConsist(line, vehicles, headS, {couplerReach, couplerHeight})` → per vehicle `{position, heading, pitch,
  trucks[2], couplers[2], spin}` (compass radians, local frame; trucks and couplers in train order). Truck pivots lie on the
  line exactly `truckCentres` apart; the body takes their chord; coupled coupler pivots stay exactly 2 × reach apart (so
  the coupled length is constant on curves); spin = distance / wheel radius. The head (front coupler face) is at `headS`
  and the train trails toward smaller s. `toThree()`, `headingPitch()`, `consistLength()`.
- `src/train/specs.ts`: types and consists from `src/train/rollingStock.json`, which `blender/train/build_train.py` also
  reads (`blender/train/NOTES.md`: the line's traffic, the consist, sources and dimensions). `trainType(id)`,
  `consistVehicles('short' | 'manifest' | entries)`, `POSE_OPTIONS`.
- `src/train/model.ts`: `TrainModels` loads `public/models/train/train_<type>.glb` (BODY, GLASS, LAMPS, MARKS_<k>, TRUCK_F/R
  with AXLE_* wheelsets, COUPLER_F/R) once per type and bakes the parts into vehicle / truck / axle / coupler frames;
  `TrainVisual(vehicles, assets)` draws one body mesh per vehicle (its road number merged in) plus glass and lamps on the
  locomotives, and the running gear as InstancedMeshes (one per truck type, one per wheelset type, one for all couplers);
  `setPoses(poses)`. Shared materials TrainPaint / TrainWheel / TrainGlass / TrainLamp (4 programs).
- `src/train/index.ts`: `createTrain({consist, line, head})` → `Train` (`root`, `setLine(points)`, `setHead(s)`, `poses`,
  `length`); re-exports the above. `src/train/debug.ts`: `?train[=short|manifest][,curve]&trainat=x,y,heading&trainspeed=m/s`
  lays a debug track (rails, ties, ballast) in Gesling Stadium by default and parks the consist on it (`cmusim.train`).
- `src/train/line.ts`: `runTrainLine(api, railwayData)` (main.ts, after load; not under `?cinematic` or `?notrain`) runs
  the manifest consist on the railway's main track on a wall-clock loop: up Junction Hollow from the map edge and
  through the Schenley Tunnel to the map's north edge, a pause, back down the tunnel and south off the map, a pause
  (`TRAIN_LINE` speed / pause). The train's materials carry `TRAIN_CLIP` (model.ts): not drawn past either end of the
  track (both at the map edge), and darkened past the portal face with the distance in, as the bore's lining is (the
  lamps stay lit). Its cars are moving collision boxes (`src/physics/boxes.ts`), stamped with the loop's clock so each box carries its velocity and turn rate (`velocityAt`; tests in `src/physics/tests/boxes.test.mjs`): the motor carries a rider along, adds the car's motion to the body when it jumps or steps off, and takes it away when it lands on one. Air control only adds speed along the wish direction (`airAccelerate` in `src/player/motor.ts`), so a fast body isn't dragged back to walking speed. Far from the camera (> `near`) it is posed every `farEvery` frames and
  hidden. `cmusim.trainLine` (`at(t)`, `state()`, `freeze(t)`); `?traint=<s>` freezes it that far into the cycle.
- Tests: `node --test src/train/tests/consist.test.mjs` (TrackLine chords, straight and curved lines: trucks on the line,
  truck centres and coupled length constant as the train moves, reversed vehicles).

Parked cars (the surface lots and the East Campus Garage roof deck; `src/parking/index.ts` is its own chunk, installed by
`src/app/play.ts` before the warm-up; `cmusim.play.parking`)
- Data: `pipeline/build_parking.py` reads the OSM `amenity=parking` areas in the AOI (multi-storey, underground and rooftop
  lots skipped unless they have a `deck`) and `data/parking.json` (per lot: name, `kind` commuter / visitor / resident,
  peak `occupancy`, paint `colour`, layout, stall angle, `paint` rows measured on the lidar, aisle `rows`, `grow` /
  `exclude` polygons, `ignore_ways`, `deck`) and writes `public/data/parked_cars.json`: car types
  `{id, length, width, height}`, a weighted colour palette (mostly white, black, greys and silvers, some blue and red),
  lots, and one row per stall `[sx, sy, sh, sw, sd, lot, type, colour, x, y, heading, u, sk, sl, z, zf, zr]` (the
  stall's centre between its dividers, heading into it, width across the dividers, divider length, the mouth line's
  skew and a centred car's place along it; the car's type, colour, centre and nose heading; its occupancy threshold u;
  for a roof-deck car the deck height under it and the deck's grade along / across it, null on the ground).
- One stall layout drives the paint and the cars: every stall is the space between two dividers of a landscape-format
  `parking` row, expanded with build_landscape.py's own math. Rows come from the landscape specs' painted `parking`
  rows first, then the lot's `paint` rows (measured: fitted to the rows of parked cars the 2024 lidar saw as gaps in
  its ground returns, checked on top-down imagery), its aisle `rows`, rows either side of the OSM `parking_aisle`
  ways, else double-loaded rows of 2.6 x 5.5 m stalls with 7 m aisles along the lot's long axis. Every generated row
  (all but the specs' own) goes to `data/landscape/parking_lots.json` (generated; edit `data/parking.json`), which
  build_landscape.py turns into markings that `src/landscape/streets.ts` drapes with the rest of the paint, in the same
  `streets:paint` tiles. A generated stall must sit inside the lot, on paved ground, clear of buildings, tree trunks
  (1 m), low lidar structures (2.9-4.8 m above the DEM), landscape lines, steps and objects, OSM lamps / poles /
  bollards, roads, footways, entrances, the lot's own aisles and the buggy race corridor (2 m past the road); a
  measured stall only of what a car standing in it would hit. Everything per stall is seeded by its id (blake2b): the
  type, colour, nose-in or backed in (angled stalls nose-in) and the car's place in the stall: always inside the lines
  (between the dividers' inner edges, behind the head line; at an angled stall's mouth no further than the outer
  divider's end) with at most 0.25 m sideways, 0.4 m along (toward the head) and 2.5 deg of yaw; a type that doesn't
  fit or would touch an obstacle gives way to a shorter one. `--report` prints, per lot, the share of the lidar's
  car-height returns inside a stall; `--debug <json>` dumps every rejected stall with its reason.
- Roof decks (`deck` in `data/parking.json`, the East Campus Garage): rows in the hero's frame G, kept off its stair
  towers, the open ramp, the crosswalk and the light-pole piers; the deck height from the hero's own heightfield,
  rebuilt from the same lidar returns (`blender/reference/east_campus_garage/src/massing.py` TILES / deck_z). Their
  dividers go to `blender/reference/east_campus_garage/roof_stalls.json`, which the hero's `blender/reference/east_campus_garage/src/facades.py` drapes on
  the deck and bakes into `public/models/east_campus_garage.glb` (the line renderer drapes on the terrain only):
  after a deck layout change re-run that script, then `node scripts/hero.mjs export|pack east_campus_garage`.
- Check: `node --test src/parking/tests/lines.test.mjs` fails if any car's footprint crosses a painted line (the
  landscape markings and the roof-deck dividers), leaves its stall's lines or offset limits, if two cars overlap, or if
  a stall lacks a painted divider.
- `src/parking/data.ts`: `parkedCars()`, the one fetch of `parked_cars.json`, shared with the NPC people's obstacle map.
- `src/parking/occupancy.ts`: pure. A stall shows its car while `u < occupancy(lot) × dayFactor(kind, hour, weekday)`
  (New York time from the sim clock `env.time`), so a stall fills and empties once a day and every player sharing the
  clock sees the same cars. Re-evaluated every 2 s; a car due to arrive where the player stands waits until they leave.
- `src/parking/models.ts`: six generic, unbranded body types (compact, sedan, hatchback, small SUV, large SUV, pickup with
  a covered bed) built procedurally at the data's exact sizes: a lofted tub and glasshouse, wheels with hubs, head and
  tail lights, grille, a blank plate, mirrors; about 240-260 triangles each. The far level is two boxes (20 triangles).
- `src/parking/index.ts`: `installParking({scene, terrain, player})` → `{group, update(dt), stats(), refresh(), dispose()}`.
  Cars are posed on the terrain (pitch and roll from the four wheel contacts), roof-deck cars on their deck plane, and merged per 64 m cell (C3) into one
  `parked:<i>,<j>` LOD whose near mesh (every car of the cell) is ONE draw within the near distance of the cell's bounds
  (low 110 / medium 160 / high 220 / ultra 320 m). Farther, to 380 / 520 / 700 / 1000 m, the cell's cars draw as two
  boxes each in the far mesh of its 256 m block (`parked:far:<bi>,<bj>`, the C3 far exception: ONE draw for all of the
  block's far cells, its index rebuilt only when a cell changes level); hidden beyond. Both are a single-instance
  `InstancedMesh` with instanceColor on the site objects' shared hard
  material (taken from an `objects:*:hard` mesh in the scene, not imported, so the main chunk gets no new export), with
  the car colours in the vertex colours and Int8 normals (the variant keys on a normal attribute): no new program. Present cars are a compacted index range, rewritten for a
  cell only when its cars change. Cars never cast shadows; one instanced draw of soft ground blobs for every car
  (`parked:blobs`, ShaderMaterial `cm-car-blob`, the C3 exception like the tree blobs) gives a contact shadow pushed
  away from the sun, fading with distance. No emissive parts: the cars stay dark at night. Collision: per cell one
  ColliderSet body `parked:<i>,<j>` (two boxes a car: the tub from 0.3 m under the ground to the beltline, the
  glasshouse to the roof), rebuilt with the cell; the walker, the third-person camera and the buggies' probe rays
  (0.09 / 0.32 m up, `src/vehicles/physics.ts`) stop at it, and buggy spawn placement sees it.

Movement modes (Phase D2; each a `MovementMode` for the D1 player controller, in its own lazily loaded chunk)
- `src/movement/swing/index.ts`: web swinging, loaded with `import('./movement/swing')`. `createSwing({ scene, trees?,
  host?, buttons? })` adds the web renderer to the scene, builds tree-crown anchors from `trees.json` records and
  registers the mode with the controller (`host.registerMode`, `host.setMode(null)` on landing); returns `{ mode, fx }`.
- `src/movement/swing/mode.ts`: `SwingMode` (id `'swing'`). While walking, the controller asks `mode.wants(ctx)` each
  frame and switches to it when the swing button finds an anchor (or the zip button a target); a press with nothing in
  reach does nothing. Phases free / firing / swing / zip / wall. Rope = one-sided distance constraint on the hand,
  solved in substeps of ≤ 0.2 m, each swept by leading rays plus `ctx.collideCapsule` (no tunnelling at 40 m/s);
  gravity ×1.35 falling and ×2.3 on the rope, quadratic drag, swing assist, speed caps, ground-clearance reel, jump boost at the
  bottom, auto-chain while held, wall cling, web zip with perch. Writes `ctx.state` (mode `'swing'`); exposes
  `anim` (`swing` / `jump` / `fall` / `idle`) for the avatar and `hints {fovOffset, lead, distanceScale, intensity}`
  for the third-person camera (the mode never moves the camera).
- `src/movement/swing/anchors.ts`: auto-aim. A 10 × 9 ray fan ahead and above against the colliders plus tree crowns
  (`AnchorPoints`, line of sight checked), scored for 12–40 m ahead, near the travel line, 30–60° up, 15–60 m away,
  walls alongside over walls across; nothing above the hand → no anchor. `findZipTarget()` for the zip / perch.
- `src/movement/swing/fx.ts`: `SwingFx`, the web (a camera-facing ribbon of 14 segments with sag, `swing-web`) and
  the anchor puffs; one transparent MeshBasicMaterial program, no shadows, no per-frame allocation, group
  `swing-fx` (`userData.dynamic`). Add it before the warm-up so its program compiles in the loader.
- `src/movement/swing/remote.ts`: other players' webs: `encodeSwingAnim` / `decodeSwingAnim` (the anchor in the
  multiplayer animation id while the rope is attached) and `RemoteWebs` (a pool of up to 6 `SwingFx` on the remote
  players' hands, same program as the local web).
- `src/movement/swing/tuning.ts`: every constant (`SWING`). `src/movement/swing/contracts.ts`: re-exports of the
  D1 contracts (`PlayerState`, `ModeInput`, `ModeContext`, `MovementMode`, `RayHit`). `src/movement/swing/harness.ts`: a `ModeContext` over any
  `Collider` and height function (tests, and the in-app probe before D1).
- Tests: `src/movement/swing/test/scenarios.ts` (fixed-step `Sim` with per-frame clip checks, the scenarios),
  `src/movement/swing/test/worlds.ts` (synthetic downtown; campus massing from `public/data/buildings.json` + lidar
  terrain), `src/movement/swing/test/node.ts` (entry bundled and run by `node src/movement/swing/test/run.mjs`),
  `src/movement/swing/test/inapp.ts` (the same scenarios on the app's real colliders, and staged third-person
  views; driven by `node src/movement/swing/test/shots.mjs --port <p>` against a dev server).

The Fence (shared spray paint, its own chunk: `installFence(app, { shared })` from `src/fence/index.ts`, then
`fence.update(dt)` in the render loop)
- `src/fence/core.ts`: what the browser and the server share bit for bit, with no imports (Node 24 runs it as is):
  the 2048 × 1024 paint atlas layout (one island per post and per rail bay, 160 texels/m, 8-texel gutters), the op
  schema (`StrokeOp`: island, colour, nozzle radius, points in quarter texels; admin `repaint` / `rollback`) and the
  `FenceState` of shared key `'fence'`, validation (`cleanStroke`) and the per-author `StrokeLimiter`, stroke →
  dab expansion (spray discs with an integer-hash speckle, drips where paint piles up, running "down" per island),
  the CPU rasterizer and the base coat.
- `src/fence/atlas.ts`: `FenceAtlas`, the atlas on the GPU: one instanced splat draw per stroke into a mipmapped
  render target, the fragment shader evaluating `core.dabAlpha` exactly; a display target composes the local
  player's pending strokes on top.
- `src/fence/sync.ts`: `FenceSync`: confirmed strokes in server order (every client ends with the same atlas),
  pending local strokes until echoed, reload on join / rollback, offline painting. Type imports only.
- `src/fence/geometry.ts`: the procedural posts and rails of paint cake (~7k triangles) and the box collider proxy.
- `src/fence/tool.ts`: the spray can (P equips, hold left mouse, 1–9 colours, [ ] nozzle), sampling at
  30 Hz, flushing a stroke every 0.2 s within the rate limits. The camera ray picks the target (the crosshair, or
  `aimNdc`, a screen point: a finger on the Fence); the mist flies from the can's nozzle to the hit, never from the
  camera. `holder` (set by `src/app/play.ts`) says who holds the can; `remote()` takes other players seen spraying.
  `src/fence/ui.ts`: the palette / nozzle panel (on touch it is the COLOUR tray).
- `src/fence/can.ts`: `SprayCans`, every can on screen in one InstancedMesh (one draw call, painted parts in the
  instance colour): in an avatar's right fist from its `hand_R` / `forearm_R` bones (third person, and remote
  painters), or at the lower right of the view (first person); it writes the nozzle the mist starts from.
- `src/fence/iface.ts`: re-exports of `SharedStateClient` / `PlayerState` (`net/shared.ts`, `player/state.ts`).
  `installFence(app, {shared, author, snapshotBase})`: a server-relative snapshot URL resolves against `snapshotBase`
  (the multiplayer server's http address). The fence mesh raycasts through its MeshBVH with a local function
  (three-mesh-bvh's `acceleratedRaycast` would pull `BatchedMesh` into the main chunk).
- `src/fence/test/harness.ts` (+ `fence.html`): dev-only test bench page; `src/fence/test/browser.test.mjs` drives
  it (two clients, GPU vs CPU, late joiner, restart, offline).
- Placement: `data/fence/placement.json` (lidar-verified, see `blender/fence/NOTES.md`,
  `blender/fence/src/measure_lidar.py`). Server side: `server/keys/fence.mjs` (`register(registry)`: validation,
  rate limits, append-only `log.jsonl`, CPU raster + PNG snapshots, admin repaint / rollback with
  `FENCE_ADMIN_TOKEN`), tests in `server/keys/fence.test.mjs` with the mock registry `server/keys/fence.mock.mjs`.

Carnegie Mellon Racing's booth (a recruiting table on the Cut, its own chunk: `installBooth(app, { car, busy })` from
`src/booth/index.ts`, installed by `src/app/play.ts` after the vehicles and the Fence)
- `src/booth/place.ts`: where it stands (`BOOTH`, the one place to move it), the club's join address, the prompt's reach, and the
  boxes the crowd walks round (`src/npc/index.ts`). Pure numbers: the minimap's label and the tests read it too.
- `src/booth/geometry.ts`: canopy, table, pull-up sign, laptop, helmet, flyers, chairs and spare wheel as one mesh (one draw), with a plain
  shadow caster on layer 3 and the collision solids. Its attribute `booth` = (weather that reaches it, glow at night): the material
  in `src/booth/index.ts` keeps rain and snow off what the canopy covers. The lamp is a `lightPoints` entry (C4), not a light.
- `src/booth/art.ts`: every print on one canvas, real glyphs, no logos; `src/booth/qr.ts`: the QR code of the join address (version 4-M).
- `src/booth/car.ts`: the race car's model merged into two still meshes. Scenery: `src/vehicles` doesn't know it.
- `src/booth/panel.ts` (+ `src/booth/booth.css`): the panel (E near the table; JOIN on touch): two lines on the club, an `<a target="_blank"
  rel="noopener noreferrer">` to its join page, and B for a race car on the walk (`spawnInFront` from a given spot). It takes the mouse through `src/ui/panels.ts`. E is caught in the
  capture phase, only while the prompt shows, so the vehicles' E never sees it; a car within reach wins.
- Two LODs hide it beyond 260 m (the car 130 m). Tests: `node --test src/booth/tests/booth.test.mjs` (place, address, QR code read back, reach) and
  `node src/booth/tests/booth.browser.mjs --port <p>` (prompt, panel, focus, link, B, collision, touch, in the app).

Dev tools
- `src/feedback/index.ts`: feedback tagging tool (`installFeedback(app)`; G or middle-click pins what is under the
  crosshair, L lists tags). No per-frame hook; its `feedback` scene group appears on first use.
  `src/feedback/pick.ts`: identification (ColliderSet for procedural buildings, three raycast of visible LODs,
  instance id maps `userData.ids` on `objects:*` and `userData.treeIds` / `treeSpecies` on `trees:*`, nearest spec
  feature for merged landscape meshes, terrain ray march). `src/feedback/highlight.ts`: highlight overlay, box and
  tag markers. `src/feedback/ui.ts`: comment box and list panel. `src/feedback/store.ts`: localStorage, the dev
  endpoint and the JSONL download. `src/feedback/types.ts`: the tag schema and `foldLines()`.

Cinematic (the launch video; its own chunk, loaded only with `?cinematic`; see `docs/CINEMATIC.md`)
- `src/cinematic/index.ts`: `installCinematic(api)` → `Cinematic` (`cmusim.cinematic`): takes over the render loop;
  preview with scrub keys and bar (`src/cinematic/preview.ts`), or capture (`begin()`, `captureFrame(i)`, `still()`)
  driven by `scripts/cinematic/capture.mjs`. The shot list `scripts/cinematic/shots.json` is bundled into the chunk.
- `src/cinematic/director.ts`: applies the shot list as a pure function of cut time t (camera, sim clock, weather,
  season uniforms, actors, the atmosphere / pipeline clocks, cloud drift), then runs `src/main.ts`'s frame steps
  (plus duck-typed `api.frameHooks`); per-shot bloom / exposure / grade and the depth of field (`src/cinematic/dof.ts`,
  a gather blur inserted before the OutputPass, reading the chain's scene depth).
- `src/cinematic/path.ts` (centripetal Catmull-Rom / Bezier, easing, arc length, shake), `src/cinematic/shots.ts`
  (schema, validation, point refs `place:` / `model:`), `src/cinematic/timeline.ts` (cuts, frame = i / fps, actor
  poses, fades), `src/cinematic/sun.ts` (sunrise / sunset from `src/atmosphere/astro.ts`): pure, tested in Node by
  `scripts/cinematic/test.mjs`.
- `src/cinematic/overlay.ts`: letterbox, fades, captions, the terminal-style title card (2D canvas, composited
  into captured frames). `src/cinematic/actors.ts`: actor registry (`registerActor(kind, factory)`) and placeholders
  for the buggy, the Fence and the avatar; uses the D1 avatar (avatar/index.ts) and, from `app.cinematicActors`
  (`src/app/play.ts`), the real buggy models and the real Fence; kind `swinger` is the avatar on a web (the D2
  swing's `SwingFx` rope from the hand to `webs[].anchor` while attached). `src/cinematic/fence.ts`: the real Fence
  (`cmusim.fence`) as actor `fence`: a fresh coat goes into its confirmed atlas (`atlas.apply`, never the shared key)
  as a pure function of the painter's position, with a paint mist; every other shot sees the finished coat.
  `src/cinematic/contracts.ts`: the D1 `PlayerState` /
  avatar types. Installed by `src/main.ts` under `?cinematic` (it removes the local avatar; `cmusim.frameHooks` ticks
  the play layer inside the cinematic's own loop).

NPCs (docs/NPC.md)
- `src/npc/types.ts`: the contracts between the NPC parts (navigation data, signals, people state, the part interface).
- `src/npc/people/render.ts`: `PeopleRenderer`, draws a `PeopleState`: at most four draws (levels of detail)
  plus one for whoever is changing between two (the only shader with a `discard`: in the others it cost half the GPU time), one
  near-cascade shadow draw for the whole crowd, and one small pose pass per frame (run in `update`, before the scene).
  Draws have no vertex attributes: each index is `vertex | person row << 16`, so one draw mixes any clothes and props. The CPU
  writes roots each frame, clip tracks only when something changes, a person's triangles only when their level or props change.
  `group.userData.maskProxy` holds a capsule round everybody on the move.
  `src/npc/people/shaders.ts`: its GLSL (pose, vertex, paint). `src/npc/people/look.ts`: seed + weather + activity → body, face,
  clothes, props and manner (pure); `src/npc/people/seed.ts`: what the seed says for life (a runner, somebody with a dog). `src/npc/people/motion.ts`: activity + speed + manner → which clips play, blended how (pure).
  `src/npc/people/data.ts`: loads `public/models/characters/npc_people.bin`: parts by `blender/npc_people/build_people.py`, clips
  retargeted from Microsoft Rocketbox by `blender/npc_people/retarget.py` on the skeleton of `blender/npc_people/clips.py`, own clips or
  bodies from a .blend by `blender/npc_people/library.py` (its docstring is the how-to), packed by `blender/npc_people/pack_people.mjs`.
  `src/npc/people/harness.ts` and `scripts/npc-people/studio.html` (`scripts/npc-people/studio.ts`): development only, crowds without the
  simulation. Tests: `src/npc/people/tests/people.test.mjs`.
- `src/npc/people/index.ts`: `makePeople`, the people part (simulation + renderer), the weather and clock it runs on, door weights.
  `src/npc/people/sim.ts`: `PeopleSim`, who is outdoors, their plans, steering, avoidance, crossing, population by 50 m cells (pure, Node
  runs it). `src/npc/people/graph.ts`: the walking graph, A* and the measured corridor of every edge. `src/npc/people/mask.ts`: 0.25 m
  bitmap of footprints, trunks, furniture and parked cars. `src/npc/people/floor.ts` (`Floors`): floors of the building models from the
  player's collision world, a few rays a frame, remembered by cell. `src/npc/people/demand.ts`: people outdoors and what they want by hour, season and weather.
  Tests: `node --test src/npc/people/tests/sim.test.mjs`, `crowd.test.mjs` (nobody through anybody, 10 minutes at three places), `flight.test.mjs` (flying: nobody in reach goes missing), `identity.test.mjs` (walking up to people: clothes, height and things stay theirs); plan-view picture: `node src/npc/people/tests/trace.mjs out.png`. What looks wrong to a passer-by, counted: `node src/npc/tests/audit.mjs [place|all] [minutes] [hour] [seed] --list`.
- `src/npc/index.ts` (`installNpcs`, imported by `src/main.ts` before the shader warm-up; `cmusim.npc`): loads
  `public/data/npc_nav.json`, builds the shared context, makes the cars and people parts it finds in the build (side by side,
  in the slices of `src/npc/slice.ts` while the loading screen is up; compiled with `pipeline.compileLate` after the first frames, before they show), and puts the vehicles' boxes in the player's `MovingBoxes` beside the train's.
- `src/npc/nav.ts`: `WalkGraph` (typed arrays, grid queries without allocation), `Router` (a shared next-step field per goal,
  computed within a per-frame budget, the least used reused), `Surface` (terrain, steps, ramps, bridge decks).
  `src/npc/kinds.ts`: the spot kinds by number.
- `src/npc/closure.ts` (`RaceClosure`): while this player is in a buggy race there is no traffic (it goes at the cut to the grid and returns out of
  sight) and nobody steps onto a crosswalk over the course.
- `src/npc/signals.ts` (`SignalClock`): green / yellow / all red and the walk phases as a pure function of the wall clock.
  `src/npc/lamps.ts`: lights the right lens of the site's traffic and pedestrian signals, two instanced draws.
- `src/npc/density.ts`: densities per quality preset, `?npc=`, traffic by hour, weekday and snow, and its least at night (`src/npc/tests/night.test.mjs`).
- `pipeline/build_npc_nav.py` (parts `npc_lanes.py`, `npc_walks.py`, `npc_spots.py`; checks `npc_audit.py`; `--plan` drawings
  `npc_plan.py`; hero collision meshes read by `scripts/npc-hero-mesh.mjs`) writes `npc_nav.json`; re-run it after a change to
  streets, landscape, buildings, parked cars or bridges.
- `src/npc/cars/index.ts`: `makeCars`, the traffic part; builds everything in slices, asks for the density, tells the simulation who is on the road.
  `src/npc/cars/tracks.ts`: lanes and turns resampled to 1 m with speed limits, conflicts, right of way, bus stops, lanes side by side
  (`networkSteps`). `src/npc/cars/heights.ts`: road heights under them (bridges followed, not jumped to).
  `src/npc/cars/clearance.ts`: which lanes and turns a car, truck or bus does not fit through, generated by `scripts/npc-fit.mjs` (drives every type
  over the network against the app's collision world; `--write` renews the table, `--check` tests it; run it after the network or the scene changes).
  `src/npc/cars/sim.ts`: `Traffic`, following, junction grants, stops, lane changes, arrivals (pure, Node runs it).
  `src/npc/cars/buses.ts`: `BusService`, the scheduled buses: lets them in, says which turn, lane and stop is theirs (docs/BUSES.md).
  `src/npc/cars/busPlan.ts`: a route on the lanes (`BusPlan`), wider lines round corners. `src/npc/cars/timetable.ts`: departures from the date, `BusClock`.
  `src/npc/cars/busSigns.ts`: their destination signs, one draw. Data: `public/data/bus_routes.json` from `data/bus_routes.json` by
  `pipeline/build_bus_routes.py` (stops: `pipeline/fetch_bus_routes.py`) and `scripts/bus-corners.mjs`. On the maps: `src/ui/busMap.ts`.
  `src/npc/cars/pose.ts`: body poses from the axles, footprints. `src/npc/cars/places.ts`: where every vehicle is, `near` circles and `boxes`.
  `src/npc/cars/view.ts`: `TrafficView`, instanced levels, lamps, springs, shadows, contact patches and light pools.
  `src/npc/cars/mask.ts`: boxes around rolling vehicles for the temporal resolve (`userData.maskProxy`), with last frame's matrices (`instanceMatrixWas`).
  `src/npc/cars/material.ts`: the one vehicle shader. `src/npc/cars/models.ts`: loads `public/models/npc/vehicles.bin`.
  Sizes: `src/npc/cars/vehicles.json`; models: `blender/npc_vehicles/build_vehicles.py`. Tests: `node --test src/npc/cars/tests/sim.test.mjs
  src/npc/cars/tests/passengers*.test.mjs`, all of the NPCs' `npm run test:npc` (three processes); one run by hand: `node src/npc/cars/tests/drive.mjs --nav public/data/npc_nav.json --cars 200`.

Performance tooling (only loaded or active with a URL flag)
- `src/perf/index.ts`: `Perf`, `LoadTimer` and the `?perf` / `?bench` / `?stress` / `?crowd` wiring.
  `src/perf/stats.ts`: frame stats and the GPU timer. `src/perf/overlay.ts`: the `?perf` box.
  `src/perf/perf.ts`: the lazily loaded half (imported only when a flag asks for it), which re-exports
  `src/perf/bench.ts` (the camera-path benchmark) and `src/perf/stress.ts` (synthetic buildings and the crowd).

## Frozen contracts

These hold in any merge order. New APIs are called duck-typed (`(x as {foo?: () => void}).foo?.()`), so a
module compiles whether or not the module it talks to has landed.

**C1 Quality.** Presets are `low | medium | high | ultra`. `ultra` is the old `high` and is opt-in; it is never a
default. `cinema` (`?quality=cinema`, `setQuality('cinema')`) is a tier over `ultra` for the offline video: content is
told `quality: 'ultra'` (with `tier: 'cinema'` in the event), and only the pipeline, the sky and the materials read the
`CINEMA` settings (`src/render/quality.ts`; the look itself is `src/render/cinema.ts`). `RenderPipeline` dispatches `window` event `'cmusim:quality'` with `detail {quality, settings}` on
construction, on `setQuality()` and whenever it hears `'cmusim:quality-request'`. `defaultQuality()` returns
the active preset. Modules keep their own tables and read `T[q] ?? T.high`. A module built before the pipeline
announces dispatches `'cmusim:quality-request'` (the `onQuality(fn)` helper in `src/landscape/util.ts` does this).

**C2 Shadows.** `sun.castShadow` never flips (flipping recompiles every program). Per-object policy:
- `userData.shadowCascade = 'near'` casts into cascade 0 only.
- `userData.shadowMaxDist = <m>` casts only within that distance of the camera.
- **Static casters** (everything not marked below) are cached: they are drawn into a tile once, over several frames, and
  again only when the camera has used up the tile's slack (~14 m near, ~60 m far), the sun turned 0.04°, or a caster in
  the tile changed (visibility, `castShadow`, instance count, `instanceMatrix.version`; noticed within ~1 s). A geometry
  edited in place, or added / removed objects, need `'cmusim:scene-changed'`. A static caster that moves is
  detected and treated as moving from then on.
- **Moving casters** opt in with `userData.dynamic = true` (C5, inherited by children), or `userData.shadowDynamic = true`
  for something that only deforms (a flag). They are drawn every frame: one draw per cascade they are in, plus a
  depth copy of the 64-texel blocks their bounds covered in the frame before. So keep the bounds tight:
  - a mesh: `boundingSphere` (its own, else the geometry's), which must hold every pose;
  - an `InstancedMesh` (≤ 512 instances): one sphere per instance, `instanceMatrix` × the geometry's sphere;
  - instances placed by your own vertex shader: `userData.shadowSpheres = { data, count }`, world-space x, y, z, r each,
    updated by you before the render.
  Crowds and traffic: one InstancedMesh per caster shape, `shadowCascade = 'near'` for people, a `shadowMaxDist` that
  matches where the bodies are visible, and a plain low-poly proxy on layer 3 when the drawn mesh is heavy.
- **Self-packing casters**: a static caster with an `intersectsFrustum` of its own chooses its instances per cascade. It is
  asked once per tile build, always with the same `Frustum` object per cascade (near first), may refill itself then, and
  must keep that set until it is asked again. Refilling does not count as a change.
- Reach: `shadowNear` / `shadowReach` m from the camera in every direction, more from the air (`LEVELS`). Tune there.
- `src/render/shadowPolicy.ts` sorts casters into the two sets on each scan; for three's own fit (cinema) it patches
  `intersectsFrustum` for the shadow frusta, so meshes keep `frustumCulled = true` and the main pass is untouched.
- Layer 3 (`SHADOW_PROXY_LAYER`) is seen only by the sun's shadow camera (layers 0 + 3). Put cheap stand-in
  casters there, and set `castShadow = false` on the detailed mesh.
- Casters under 0.8 m never cast.
- Instanced casters set an explicit instanced `customDepthMaterial`.

**C3 Grid.** World cells are 64 m: `floor(x / 64), floor(y / 64)` in local east/north. Each `InstancedMesh` or
merged static mesh covers one cell and has tight bounds. No campus-spanning meshes. A hero building is
its own unit, positioned at its base centre. Far impostors are the one exception: a 256 m block (4 × 4 cells) may
draw as one mesh while the camera is beyond a per-preset distance from all of it (`src/buildings.ts`
`BuildingBlock`); its 64 m cells take over again as it comes nearer. Trees (`src/landscape/treeField.ts`) are the other:
near ones are packed per view, casters per cascade tile, far cards sit in 512 m blocks.

**C4 Scene change.** After any late add or remove (streamed heroes, crowd cells, quality rebuilds), dispatch
`window` event `'cmusim:scene-changed'` (optional `detail {source, id}`). Lamps come only from
`userData.lampHeads` (object-space heads on an `InstancedMesh`) and `userData.lightPoints` (world-space
points on any `Object3D`). Nothing scans the scene on a timer.

**C5 Static vs dynamic.** `userData.dynamic = true` marks objects that move. Everything else gets
`matrixAutoUpdate = false` and frozen world matrices after placement.

**C6 Names and measures.** Keep the existing top-level names, because `cmusim.layers()` / `setLayer()`
attribution matches on them: `terrain`, `buildings`, `model:<osm id>`, `objects`, `streets`, `plants`,
`trees`, `grass-ring`, `SkyDome`, `Precipitation`, `bridges`, `railway`, `stress`, `race`. Wrap every load or build step in
`performance.measure('cm:<step>')`.

## Hero buildings

A hero is a hand-built glb that replaces one procedural OSM building. Adding one is a data operation:

```
node scripts/hero.mjs all <slug> --osm way/N     # ref → blend → verify → export → pack → manifest
```

| Piece | Role |
|---|---|
| `scripts/hero.mjs` | stage runner (`ref`, `blend`, `verify`, `export`, `pack`, `manifest`, `stats`, `all`; `--dry-run`) |
| `pipeline/export_reference.py` | OSM footprint + lidar points + DSM/DEM patch → `blender/reference/<slug>/ref.json` |
| `blender/scripts/new_building.py` | bootstraps `blender/<slug>.blend`: `REF` collection, `<SLUG>`, `<SLUG>_MASSING` |
| `blender/scripts/import_reference.py` | builds the `REF` collection from ref.json (used by new_building.py) |
| `blender/scripts/hero.py` | headless entry point, `-- <slug> stats|verify|proxies|export`; opens read-only and never saves |
| `blender/scripts/kit/common.py` | collection lookup, object walk, triangle/material stats, CLI args, `CMUSIM_RESULT` JSON lines |
| `blender/scripts/kit/proxies.py` | builds `SHADOW_<SLUG>` (≤ 3k tris) and `COLLIDER_<SLUG>` (≤ 16k tris) |
| `blender/scripts/export_glb.py` | glTF export. Legacy `exec()` form with `MODEL_COLLECTION`/`OUT_GLB` is unchanged; `EXPORT_PROXIES`/`EXPORT_EXTRAS` globals opt in |
| `blender/scripts/verify_against_lidar.py` | roof residuals and IoU against the lidar |
| `blender/scripts/render_view.py` | headless WORKBENCH/EEVEE view renders (hold a render-lock slot) |
| `scripts/model-pack.mjs` | dedup, flatten, join by material, ≤ 8 meshes, weld, meshopt; JSON report; `--glass-id` |
| `data/heroes/README.md` | manifest schema; one `data/heroes/<slug>.json` per hero |
| `pipeline/build_buildings.py` | merges manifests over `data/overrides.json` (the manifest wins) into `public/data/buildings.json` |
| `tools/skills/hero-building/SKILL.md` | the process, budgets and pass prompts for modeling agents |
| `tools/workflows/model-buildings.js` | parallel lanes over the skill's passes, plus serialized integration |

`public/data/buildings.json` gives a hero's building `model`, `modelNote`, `hero {slug, metrics}` and,
when set, `lighting {floorHeight?, spacing?, warm?, intensity?, off?}`. Ids in `hideProcedural` are dropped.
A manifest with `standalone {x, y, type?}` (a sculpture such as `walking_to_the_sky`) replaces no OSM building:
it becomes a model-only entry (`parts: []`) keyed by its `osm` id (`node/N`).

### glb conventions

The contract between `blender/scripts/kit`, `scripts/model-pack.mjs` and the runtime hero loader. Every hero
glb goes through `hero.mjs export` and `hero.mjs pack` (`hero.mjs manifest` refuses a model whose
`blender/reference/<slug>/hero/pack.json` is missing or not ok). A glb without proxies still loads, on runtime
fallbacks (every visual triangle as shadow caster and collider), but that breaks the per-hero budget.

- **Visual nodes** are everything not named below. They are joined to one primitive per material (materials
  are never merged) and grouped into ≤ 8 meshes in world space. Positions are quantized
  (`KHR_mesh_quantization`, `EXT_meshopt_compression`), so loaders must use the node matrix and convert to
  Float32 before building colliders.
- **`SHADOW_<SLUG>`**: one opaque mesh, ≤ 3k triangles, no material. Built from `<SLUG>_MASSING` when it has
  meshes, otherwise from the opaque meshes ≥ 0.8 m. The runtime puts it on `SHADOW_PROXY_LAYER` only, and the
  visual meshes stop casting.
- **`COLLIDER_<SLUG>`**: ≤ 16k triangles (8k collapse-decimated the upper floors of the big heroes until fliers passed
  through roofs), no material, never rendered (`userData.collider = 'proxy'`). Built from every
  render mesh, per loose part: facade relief (sticks thinner than 0.2 × 0.35 m that hug a larger surface: mullions,
  frames, trims) is dropped, including in detail objects (`cm_collide = 0`, `*_DETAIL`), whose panels and projecting
  parts still collide; the walk zone (4.5 m, else 3.2 / 2.6 m over the lidar terrain `REF_terrain`) stays exact
  and only what is above it is decimated or boxed. Doorways, arcades and sidewalks under canopies keep their
  openings (`node scripts/walk-audit.mjs` checks them). Whole small objects become boxes only as a last resort.
- **`SIGN_<n>`**: signage panels kept as their own nodes, with glTF extras `{"text": "..."}`. A panel node (≤ 48
  triangles) gets the text drawn on its largest outward face by `src/render/text.ts`; a node with more triangles is
  taken to be modelled letters and is left as is. `data/signs.json` supplies the wording per slug and node when the
  glb has no extras (or always, with `override`), and the look (font, colours, effect, which side of a closed panel
  with `face`). Lettering a hero has no panel for goes in `data/landscape/building_lettering.json` (`lettering`
  objects in the plane of the wall).
- **Materials**: glazing is found by name. `*Glass*` is open glass, `*SpandrelGlass*` is opaque spandrel,
  `*GlassRail*` is a rail, `*Vault*` / `*Atrium*` glow fully at night. Use the same name for the same real
  material across heroes, because the runtime shares materials by name and colour.
- **`_GLASSID`** (optional, `--glass-id`; three.js attribute `_glassid`): a per-vertex float on glazing
  primitives. 1 = open glazing (lit as a whole at night), 0 = punched window (one room). The rule matches the
  runtime fallback in `src/render/archLighting.ts`, so the runtime can skip its own classification.

### Hero runtime (HeroManager, ColliderSet)

- `HeroManager` (`src/heroes/manager.ts`): `add(building, {eager?, spawn?, url?})`, `update(camera)`,
  `heroFor(root)`, `addMeshHook(root, hook)`, `setRenderer(renderer, scene)`, `setQuality(q)`, `setFocus(points)`
  (points where the camera is about to be: a hero within the LOD1 distance of one streams LOD0 in and keeps it, as if the
  camera were there; the sit-and-watch tour streams its next shot with it).
  Each hero is a `HeroLOD` named `model:<osm>` with LOD0 (≤ 8 merged meshes, streamed in and out by
  distance to its bounding box), LOD1 (the far shell: the visual geometry merged in the glb's own vertex colours,
  glazing tinted dark, thin parts under 0.3 / 0.6 m dropped while over 16k triangles, one draw), the layer-3 shadow proxy, and the
  collision proxy. Each root also holds invisible one-triangle stand-ins, one per LOD0 material (`warm:<osm>`):
  `compileAsync` walks invisible objects too, so the loader compiles every program a later stream-in needs and a
  stream-in compiles nothing (`RenderPipeline.compileLate()` binds the scene pass's HDR target first: a compile
  against the canvas would build tone-mapped variants the scene never draws). A stream-in runs one step per idle slot (fetch, one merged class, one mesh's hooks),
  then `'cmusim:scene-changed'` fires. A stream-out frees LOD0's GPU buffers and keeps its CPU geometry (merged and
  classified) in a 32 MB LRU (all 13 heroes take about 20 MB), so a return is an upload. Beyond the LOD1 distance, stream-in waits while the camera
  flies fast (> 40 m/s) or high (> 80 m above the hero's base), and `streamOut` is far past `streamIn`
  (low 300 / 520 m), so an aerial orbit doesn't churn levels; the LOD1 shell carries far views.
- `src/heroes/conventions.ts` mirrors the glb conventions above (prefixes, `glazingRole()`, `SHADOW_PROXY_LAYER`).
  `src/heroes/materialLibrary.ts` holds the shared canonical materials and merge classes.
  `src/heroes/proxies.ts` holds LOD0 merging, the warm stand-ins and proxy extraction; the manager imports it lazily
  (its own chunk).
- **Hero pack.** A production build runs `src/heroes/bake.ts` over every hero (cached in `.vite/hero-pack`) and emits
  meshopt-compressed files: the resident parts of all heroes in six files, nearest the spawn first, and one file per LOD0.
  `src/heroes/pack.ts` decodes them in workers. Without a pack (the dev server) the manager reads the glbs as before.
  Change `src/heroes/proxies.ts` or the glb conventions and the next build bakes again.
- `ColliderSet` (`src/physics/colliders.ts`): one `MeshBVH` per source (`'procedural'`, `'landscape'`,
  `'bridges'`, `'railway'`, `'model:<osm>'`). API: `add(id, meshes, {sync?})`, `remove(id)`, `has(id)`,
  `raycastFirst(ray, side, near, far, filter?)`, `shapecast(callbacks)`, `ready`. BVHs are built in
  `src/physics/bvhWorker.ts` when Workers exist. Mesh flags: `userData.collider === false` never collides, and
  `'proxy'` replaces the other meshes of its source. The player only needs the `Collider` shape
  (`raycastFirst`, `shapecast`).

## Rendering services

- **Quality tables (C1).** `src/render/quality.ts` has `QUALITY[q]`: `pixelRatio`, `msaa`, `aa`, `lean`, `shadowMap`,
  `shadowNear`, `shadowReach`, `shadowFar` (cinema), `shadowRadius`, `shadowCasters`, `ao`, `aoSamples`, `bloom`, `lampLights`, `envSize`, `detail`,
  `shading` (the compiled `#define CM_DETAIL` tier: 0 low, lean texture noise, no bumps, cheap IBL; 1 medium; 2 high /
  ultra, full procedural; 3 cinema, full plus the cinema terms), `skyClouds` (`'baked'` low / medium / high,
  `'live'` ultra, `'cinema'`; see `src/atmosphere/sky.ts`), `samples` (cinema sub-frames). `CINEMA` is the cinema tier's
  settings (ultra with 4096² cascades, 32 AO samples, a 512² IBL).
  `RenderPipeline.setQuality(q)` and `override({...})` change them. Content modules keep their own tables
  (tree/plant density, grass radius, hero distances) keyed by preset.
- **Events.** `'cmusim:quality'` `{quality, settings}`, `'cmusim:quality-request'`,
  `'cmusim:scene-changed'` `{source?, id?}`, `'cmusim:warmup'` `{phase: 'begin' | 'end'}` (dispatched by
  `RenderPipeline.warmup()`; a system that hides objects at load, like the crowd's cells, shows everything it
  can draw on `begin` so their programs compile, and restores on `end`).
- **LampRegistry** (`src/render/lamps.ts`): collects `lampHeads` and `lightPoints` on construction, on
  `'cmusim:scene-changed'` and on the first night frame. `nearest(x, y, z, n, idx, d2)` fills preallocated
  arrays for the pooled point lights.
- **ShadowPolicy** (`src/render/shadowPolicy.ts`) enforces C2 and exports `SHADOW_PROXY_LAYER = 3`.
- **SceneCull** (`src/render/sceneCull.ts`) keeps the drawables of every frozen scene root (C5) in packed arrays. For the
  length of a render it swaps `scene.children` for the ones that touch the frustum about to be walked (the camera, then
  each shadow cascade); three's own tests still run on that list. Matrix updates only visit `userData.dynamic` and
  auto-updating subtrees, so code that moves a frozen object must call `updateMatrixWorld(true)` on it. Adding or
  removing a child re-lists its root; `castShadow`, `frustumCulled` and bounds are re-read on `'cmusim:scene-changed'`
  and `'cmusim:quality'`. LODs in view update every frame, the others within 8 frames (at once after a jump).
  A second camera in the same frame goes through `pipeline.glance()` (`SceneCull.glance`), after `render()`: a plain `renderer.render(scene, other)`
  would update LODs, merge batches and spend the shadow update for that camera. A new system that draws only what the main camera
  sees must ask `rearView` too, or it is missing in the mirror.
- **DrawBatch** (`src/render/drawBatch.ts`): a merged world-space copy of the frozen meshes that share a material. Picking,
  colliders, layers and LODs keep using the meshes. A mesh that streams, or whose vertices, matrix or material change
  after load, needs `userData.noBatch = true` before `cull.batchAll()` in `src/main.ts`; a temporary repaint can dispatch
  `'cmusim:batching'` with `detail: false`. `SceneCull` merges at most 2 ms a frame, nearest and ahead of the flight first, and
  uploads one waiting batch per frame; what is seen before its batch is ready draws as separate meshes. The cached shadow tiles draw them through
  `ShadowCascades.pack` (`SceneCull.pack`): some members have given up their CPU arrays and can't be drawn alone.
- **Depth first** (`src/render/depthFirst.ts`): a building mesh drawn on its own (the streamed LOD0s) whose radius is at
  least `DEPTH_SIZE` of its distance is also drawn before everything else into depth only, slightly behind its surface, so
  walls hidden by nearer ones are not shaded. A material opts in with `userData.depthFirst` and must never `discard` or
  move vertices in its shader. No twin is drawn while the material still compiles (its depth alone would be a hole).
- **gpuTier** (`src/render/gpuTier.ts`): default preset from the WebGL renderer string. Mobile and older integrated GPUs (UHD / HD Graphics) start at `low`,
  the faster integrated ones (Radeon, Iris, plain Apple M) at `medium`.
  Phones and tablets (a coarse primary pointer and no fine one) start at `low` whatever the string says
  (`detectQuality()` in `src/render/quality.ts`). That is Auto; `?quality=` wins, then the Graphics picker's saved
  choice (`startQuality()` / `defaultQuality()`; the rules in `src/render/qualityAuto.ts`). In Auto a sustained frame
  rate under ~24 fps steps down one preset at runtime (`src/render/qualityControl.ts`). Once every shader is ready and
  the camera has been still for a few seconds, Auto also times a few frames and moves one preset up or down; the result is
  kept per GPU, build and window size. All its numbers are in `AUTO` (`src/render/qualityAuto.ts`).
- **Programs.** The loader starts each part's programs as soon as it is built (`RenderPipeline.precompile()`), and
  `warmup()` starts all the others, nearest first, before the game is ready. It waits for what the start position shows in
  any direction, the shadow depth and the post passes, and `TAIL_MS` for the rest; a material still compiling then draws
  as a plain standard one (`src/render/compileGate.ts` `plain()`), so no object is ever missing and no frame waits. The full
  ground shader has a tier-0 stand-in that fades out (`standIn()`). `settled()` resolves when all are ready (in the shadow-depth pass each caster
  re-keys the shared depth material it is handed, because three doesn't re-key on normals alone: the positions-only
  hero shadow proxies need their own variant); `warmup(presets)` can warm other
  presets too, but the loader doesn't, to keep load time down. Night, shadows and weather must not compile new
  programs. A switch to a preset that wasn't warmed compiles its programs behind the current preset, which keeps
  drawing (`precompilePreset()`): post passes, then the scene's and the casters' own depth programs a few per frame, then
  the wait for the driver, then one off-screen run of the passes. Nothing of the next preset may be drawn before its
  program is ready: that draw waits for everything queued before it (a freeze of 10 s once). The swap itself still
  takes one long frame, some 0.2 s, and up to 0.7 s to ultra (Ryzen 4750U).

## Performance budgets

Measured on the real GPU of a Ryzen 7 PRO 4750U laptop (integrated Radeon, 15 GB RAM) at `low`:

| Budget | Value |
|---|---|
| frame rate | ≥ 30 fps over `?bench` |
| draw calls | ≤ 300 per frame, of which ≤ 120 are shadow passes |
| triangles | ≤ 3.5M per frame, all passes |
| shader programs compiled after the loader | 0, including night, shadows, weather and quality switches |
| per hero | ≤ 8 main-pass draws, 1 shadow draw per cascade, 0 new programs, ≤ 60k tris, shadow proxy ≤ 3k, collider ≤ 16k |
| 1,000 agents (crowd) | ≤ 0.5 ms CPU per frame |
| main JS chunk (`npm run build`, `dist/assets/index-*.js`) | ≤ 1,058,857 B; debug, perf, SMAA/GTAO, sign text, banners, flags, the weather panel, the player motor, avatar + social, multiplayer, the minimap, the feedback tool, the play layer (`src/app/play.ts`) and each of its features (web swing, buggies, the Fence, race mode, parked cars), the low tree module (`src/landscape/treeLow.ts`), the leaf-off tree module (`src/landscape/bareTrees.ts`), the steam plume (`src/landscape/plume.ts`), the touch controls (`src/ui/touch/index.ts`), the cinematic, the sit-and-watch tour (`src/idle/index.ts`), the freight train (`src/train/index.ts`) and the workers are separate chunks |

`renderer.info` counts are whole-frame totals: `src/perf/stats.ts` resets them once per frame.

## Measurement protocol

- **Worktrees.** Each parallel package works in `../.cmusim-wt/<id>` on branch `perf/<id>`, with a
  `node_modules` junction to the main checkout, and runs its own `npx vite --port 518x --strictPort`
  (5181–5188 in package order). Pass `--port` to `scripts/probe.mjs` and `scripts/shot.mjs`. Pipeline runs in a
  worktree read raw data through `CMUSIM_RAW=<main>/data/raw`.
- **Baseline first.** Record the numbers on unmodified code before changing anything.
- **Headless is for logic and counts.** SwiftShader renders about one frame every few seconds. Use it for
  `renderer.info` counts, same-page ratios and deterministic logic (call `cmusim.player.update(1/30)` in a
  loop), never for fps or time-based movement. `scripts/probe.mjs` runs JS in the app and prints JSON.
- **Render lock.** `scripts/render-lock.mjs` is a machine-wide semaphore (3 slots). `shot.mjs` and `probe.mjs`
  take a slot themselves. Chrome sessions and Blender view renders must `acquire <label>` … `release <label>`.
- **Real-GPU benches** run only through the integrator, on `vite preview` (production build), holding the
  exclusive `render-lock --gpu` slot, in one Chrome tab: `?bench=low,medium,high&perf`, then read
  `cmusim.benchResults`. Use `?stress=N&crowd=M` for capacity planning.

## How to

**Add a hero building.** Follow `tools/skills/hero-building/SKILL.md`. In short: run
`node scripts/hero.mjs all <slug> --osm way/N --glass-id` once the modeling passes are done (the lidar
thresholds and the `--accept-iou "<reason>"` waiver live in `blender/scripts/kit/common.py`). Then run
`cd pipeline && uv run python build_buildings.py`, check the building in the app, and commit only that
building's files. Never edit `data/overrides.json` for a hero.

**Add a landscaped area.** Follow `tools/skills/landscape-area/SKILL.md`: context pack, one subagent per
area writing `data/landscape/<area>.json`, `build_landscape.py --check <area>`, rebuild, view, commit.

**Add a quality knob.** A pipeline-level knob is a new field in `QualitySettings` with a value for all four
presets in `src/render/quality.ts`, applied in `RenderPipeline.applyQuality()`. A content-level knob is a local
table `{low, medium, high, ultra}` in the content module, read as `T[q] ?? T.high` inside an `onQuality` /
`'cmusim:quality'` listener. Rebuild only what changed, then dispatch `'cmusim:scene-changed'`. Every variant
must already be compiled in the loader (warm it), so switching presets compiles nothing.

**Add a character type.** Follow the crowd template (`src/characters/crowd.ts`):
structure-of-arrays state, agents bucketed into 64 m cells (C3) with one `InstancedMesh` per cell and LOD,
distance-tiered ticks, `userData.dynamic = true` (C5), an instanced `customDepthMaterial` when it casts
(C2), a `'cmusim:scene-changed'` event when cells appear or disappear (C4), and a `'cmusim:warmup'` listener
that shows hidden cells during the warm-up. Budget: 1,000 agents ≤ 0.5 ms. To ship one in the production app
(not only behind `?crowd`), construct it in `src/main.ts` before the warm-up and call its `update(dt)` in the
render loop; check with `scripts/counts.mjs --query "crowd=N"` that `programsAtReady` equals the count after
30 frames.

## Integration checklist

The duck-typed wiring points to check after merging packages (in `src/main.ts` unless noted):

1. `RenderPipeline` is constructed before content and answers `'cmusim:quality-request'`. Content modules
   (`src/landscape.ts`, the hero manager, the crowd) subscribe to `'cmusim:quality'`.
2. Hero buildings load through `loadModels` (`src/models.ts`) into the hero manager, with the resolved start
   pose. Each hero root is named `model:<osm id>`.
3. `buildCollider` (`src/player.ts`) fills a `ColliderSet`: one body per source (`procedural`, `landscape`,
   `bridges`, `railway`, `model:<osm>`), assigned to `player.collider`.
4. `lightHeroBuilding` (`src/render/archLighting.ts`) runs per hero, uses `building.lighting`, and its anchor
   carries `userData.lightPoints`.
5. `LampRegistry` and `ShadowPolicy` rescan on `'cmusim:scene-changed'`. Every late add or remove dispatches it.
6. Shaders the start needs compile in the loader, the others in the background (`RenderPipeline.warmup()`, which
   brackets its look at the whole scene with `'cmusim:warmup'`).
7. `public/data/places.json` drives spawn, `?place=` and the bench segments (`src/app/places.ts`).
8. `cmusim.layers()` still lists the C6 names, and `performance.measure('cm:<step>')` covers each load step.
9. Run `npx tsc --noEmit`, `npm run build` (main chunk budget), `npm run check:arch` (strict: nothing left under
   "Planned") and `scripts/counts.mjs`, then one exclusive real-GPU bench.
10. Generated data is regenerated and committed by its owner only: `public/data/buildings.json` by hero
    integration, `public/data/landscape.json`, `ground.json`, `streets.json` and `trees.json` by landscaping.
    `public/data/parked_cars.json` and `data/landscape/parking_lots.json` read all of those: rebuild them (`cd pipeline && uv run python build_parking.py`)
    after a landscape, tree, street or race-course change that touches a lot, and commit it with that change.
    `public/data/bridges.json` (and the kerb cut in `streets.json`) reads the terrain, ground, streets and landscape at
    the deck ends: after `build_ground.py`, or a terrain or landscape change near a bridge, rerun
    `uv run python build_bridges.py` and `npm run check:bridges`.
    `public/data/railway.json` reads the terrain, `streets.json` and `bridges.json`: after a terrain change in Junction
    Hollow (the `schenley_portal_*` patches included) or a change to `data/railway.json`, rerun
    `uv run python build_railway.py`.
    `public/data/bounce.bin` reads the terrain, ground colours, buildings, hero models, landscape walls, trees and bridges:
    run `npm run bake:bounce` last, after all the others (`npm run check:bounce` says whether it is stale).
11. Avatar and multiplayer: `startSocial()` (`src/app/social.ts`) runs before the warm-up, builds the `LocalAvatar` and,
    only with a built-in server (`src/app/buildMode.ts`) or, in dev and local builds, `?server=`, `startMultiplayer()`; `social.update(dt, …)` follows `player.update(dt)`
    in the loop, `cmusim.teleport()` calls `social.teleported()`, and `cmusim.avatar` / `cmusim.net` / `cmusim.players`
    expose them. The minimap is installed after `window.cmusim = api` (not under `?bench`) and reads `cmusim.players`.
    `npm run test:server` checks the server and client end to end.
12. The feedback tool is installed after `window.cmusim = api` with `if (DEV_TOOLS) void import('./feedback').then((m) => m.installFeedback(api))`
    (its own chunk, not in production builds; G / middle-click pins, L lists). `node scripts/feedback-probe.mjs --port <p> --cleanup` checks it end to end.
13. Play layer (Phase D2): `startPlay()` (`src/app/play.ts`) runs after `startSocial()` and before the warm-up, so the
    swing web, the buggy materials (a hidden warm-up buggy), the Fence (it also compiles its own programs) and the race
    markers compile in the loader; `play.update(dt)` follows `social.update()`. The controller gets the 'swing' and
    'drive' modes and the swing's mode trigger; the server registers 'race' and 'fence' in `server/src/keys.ts`.
    Keys must not collide (`docs/CONTROLS.md` is the map, the loading screen prints its summary). Checks:
    `node src/movement/swing/test/run.mjs`, `node --test src/vehicles/tests/buggy.test.mjs`,
    `node --test server/keys/fence.test.mjs`, `node server/keys/race.test.mjs`, `node scripts/cinematic/test.mjs`,
    `npm run test:server`, and in the app `node scripts/play-check.mjs --port <p> [--out <dir>]` (swing, buggy, Fence,
    race grid, two clients through a real server, programs after load).
14. Cinematic (D3): `?cinematic` installs `src/cinematic` after `window.cmusim = api`; systems in the render loop that
    must keep running inside its loop go into `cmusim.frameHooks`, real actors into `cmusim.cinematicActors`.

## Tooling

- `scripts/shot.mjs`: headless screenshot of a URL query (render-locked).
- `scripts/sign-shots.mjs`: eye-level screenshots of the signs with text, one headless session (render-locked).
- `scripts/probe.mjs`: run JS in the headless app and print JSON (render-locked).
- `scripts/play-check.mjs`: the play layer end to end in the headless app (render-locked): swing through the controller
  trigger, a buggy on Schenley Drive, spraying the Fence, a race grid, and with a memory-only server two clients that see
  each other's webs, buggies, paint and race; programs after load; `--out` writes screenshots.
- `scripts/walk-audit.mjs`: the clipping audit. Stepped walks, runs and flights (`player.update(1/30)`) into every hero
  (fly at 1 m, 75 m/s at half height, and 25 m/s at 60 % and 85 % of the roof height: modes walk, run, fly, flyfast, flyroof),
  nearby procedural buildings, landscape walls, objects, steps and ramps, bridges and tree trunks, plus the covered
  passages (the Purnell arcade); prints a table of tunnelling, visual-shell crossings, enclosed ends, under-terrain
  ends and trunk hits, exit 1 on any. `--map x,y,w,h` prints a clearance map. Its in-page half is
  `scripts/walk-audit.page.js` (imported through a Vite dev server it starts itself unless given `--port`).
- `pipeline/tree_hero_clash.py`: trees vs hero buildings (`cd pipeline && uv run python tree_hero_clash.py`, exit 1 on any
  unresolved clash). Decodes every `data/heroes/*.json` glb (meshopt, through the repo's `@gltf-transform` in Node) and
  tests each tree in `public/data/trees.json`: trunk inside a closed volume, under hero geometry (arcade, roof, deck) or
  in a wall, and a crown cylinder (drawn radius, crown base to h) that holds collider geometry more than 0.5 m deep.
  Fixes go in `data/tree_overrides.json` or the area's `trees.edit` / `trees.remove`; `"heroClash": "<kinds>"` on an
  entry acknowledges a clash kept on purpose. Run it after every hero integration and every tree change.
- `scripts/bridge-joins.mjs`: the bridge join audit (`npm run check:bridges`, data only): at every deck end, the walking
  surface (the deck as `src/bridges.ts` triangulates it, or the terrain as `heightAt()` answers it) along lines across
  the deck, 2 cm steps; exit 1 on a step over 3 cm, a crack over 5 cm, an edge end that dives, or two decks overlapping.
  `scripts/bridge-joins.browser.mjs --port <p>` checks the same joins in the app against the whole ColliderSet (hero
  landings and facades), then walks the player and drives a buggy across every bridge with scripted input and logs
  step-ups, falls, stops, airborne frames and jumps (render-locked).
- `scripts/bounce-bake.mjs`: bakes `public/data/bounce.bin` (`npm run bake:bounce`, no GPU, two low-priority threads; `--area x,y,r`
  for a small piece, `--check` for staleness) from the world `scripts/bounce-scene.ts` builds with the app's own modules, with the
  ray tracer in `scripts/bounce-trace.mjs`. `scripts/bounce-check.mjs` compares the grid with traced light at random
  places a walker sees: error, leaks, and how much the ambient light changes.
- `scripts/gpu-bench.mjs`: real-GPU cpu / gpu ms per place, per pass and layer (`--ab`) and along a flight (`--fly`), in a
  headless Chromium on the hardware GPU with serialized frames (takes the exclusive GPU lock itself). Use it for every before / after.
- `scripts/load-bench.mjs`: real-GPU load time per phase, shader programs, memory and hitches after loading.
- `scripts/render-lock.mjs`: the machine-wide render semaphore.
- `scripts/progress_shot.py`: framed aerial EEVEE renders of work-in-progress .blend files.
- `scripts/hero.mjs`, `scripts/model-pack.mjs`: the hero kit (above).
- `scripts/counts.mjs`: headless draw-call, triangle and program counts per viewpoint × quality, with per-layer deltas.
- `scripts/fly-trace.mjs`: headless per-subsystem CPU trace of a bench segment (or a `--walk` path, with `--query` URL
  parameters such as `place=hunt`) stepped frame by frame (draw calls stubbed, so a frame's time is its CPU work): spike
  frames, rescans, shadow tiles, uploads, programs, hero stream steps and events, and a CPU profile (render-locked).
- `scripts/foliage-counts.mjs`: headless plant / grass / tree draws, instances and triangles per pass, per preset and viewpoint.
- `scripts/quantize-terrain.mjs`: writes `public/data/terrain.u16d.bin` (quantized heights) from the pipeline's terrain.
- `vite.config.ts` also registers `scripts/vite-glsl-min.mjs` (build only): it drops line indentation, whole-line
  `//` comments, trailing `//` comments after code and trailing blanks inside GLSL template literals of every chunk
  (~15 kB of the main chunk). Newlines stay, so `#include` and single-line `.replace()` anchors still match; never
  anchor a shader patch on indentation or a comment.
- `vite.config.ts` registers `scripts/vite-feedback.mjs`: the dev/preview endpoint `/__cmusim/feedback` that appends tags
  to `data/feedback/feedback.jsonl` of the main checkout (thumbnails in `data/feedback/thumbs/`, both git-ignored).
  `scripts/feedback.mjs` lists and resolves tags, `scripts/feedback-probe.mjs` is the tool's end-to-end check, and
  `tools/skills/triage-feedback/SKILL.md` is the fix loop.
- `scripts/cinematic/capture.mjs` (frame-by-frame PNG capture of a cut, headless or `--gpu` in the real Chrome; `--stills`,
  `--test`, `--resume`; reuses frames from its frame cache unless `--fresh`), `scripts/cinematic/assemble.mjs` (a cut
  from already-rendered frame ranges, no rendering), `scripts/cinematic/encode.mjs` (ffmpeg: H.264 master + web version,
  optional VP9, a size-capped share copy, music with `--audio`),
  `scripts/cinematic/test.mjs` (camera-system tests and `shots.json` validation). See `docs/CINEMATIC.md`.
- Deployment (docs/DEPLOY.md): `scripts/fly.mjs` (runs flyctl from PATH or `~/.fly/bin`; `npm run deploy:server`,
  `deploy:server:dev`), `scripts/server-admin.mjs` (the operator API: players, kick, ban, Fence rollback / repaint),
  `scripts/server-backup.mjs` (pulls the server's files through `/admin/backup`), `scripts/name-filter.mjs` (checks names
  against `data/name_filter.json`). `npm run build:prod` / `build:dev` build the production / dev site.
- `scripts/idle-tour.mjs`: the sit-and-watch shot list check (data only, no browser): every shot of
  `data/idle_tour.json` sampled at 30 Hz as the app bakes it, against the terrain (`heightAt()` decoded as in
  `scripts/bridge-joins.mjs`), every building part's footprint (2.5 m aside, 3 m over its top), the tree crowns of
  `src/avatar/crowns.ts` grown by 1.2 m and the trunks, and the map edge; prints length, top speed and turn rate per shot,
  exit 1 on any fail. `--ground x,y;...` prints terrain heights for authoring. Its in-app half,
  `cmusim.idle.tour.validate()`, rays the real ColliderSet (1.5 m in six directions, and between samples) and the crowns.
- `scripts/check-architecture.mjs`: keeps this file honest (`npm run check:arch`; `npm run check:arch:planned`
  accepts the paths under "Planned" while packages are in flight).
- Agent workflows: `tools/workflows/perf-pass.js` (profile, plan, parallel packages, integrate, verify) and
  `tools/workflows/model-buildings.js`. The backlog is in `docs/BACKLOG.md`.

## Planned

Modules being added by parallel packages go here while they are in flight (repo-relative paths, so
`npm run check:arch:planned` accepts them). When one merges, move its entry into the module map above;
`npm run check:arch` fails while a landed path is still listed here. Nothing is planned right now.
