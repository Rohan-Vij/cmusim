# CMU Sim backlog

Overnight run started 2026-11-30 ~23:45; the user is back 2026-12-01 09:00 PST. Items are ordered roughly by when they run.

## Running
- **perf-pass workflow** (`tools/workflows/perf-pass.js`): bench tooling, then 5 profilers, 3 architects + judge, parallel packages, integration, adversarial verification.
- **model-buildings workflow** (`tools/workflows/model-buildings.js`): starts when perf profiling ends. It runs 3 lanes of headless Blender. Order: TCS Hall, Hamburg, CIC, Gates+Hillman, Newell-Simon, Purnell, Cyert, Warner, Smith, Morewood E-Tower, Morewood Gardens, Scott, Wean, Doherty, Hamerschlag, Roberts, Cohon UC.

## After perf-pass merges (code agents, on the new architecture)
1. **Feedback tagging tool.** While walking, point at a mesh to highlight it and identify it (building/part id, landscape spec id + area, tree id, model mesh/material, terrain cell). Add a comment, store it, and export it to `data/feedback/*.jsonl` through a dev-server endpoint (with a download fallback). Each entry includes camera pose, a reproduce URL and a thumbnail. Add a skill to triage and fix the entries.
2. **Ground transitions.** Surface boundaries are jagged wherever they don't follow the class-map grid: sidewalk ↔ road, sidewalk ↔ grass, angled paths. Fix it with anti-aliased, distance-based edges in the ground shader, plus higher resolution near the camera. Build real curbs: continuous, with rounded corner returns at intersections, curb ramps at crosswalks, and no jagged cut-offs.
3. **Foliage budget.** The user OK'd reducing or removing scattered plants, groundcover and grass wherever it measurably helps performance. Keep the trees.
4. **The Cut.** Model the *Walking to the Sky* sculpture (Borofsky, 2006) at its real spot from lidar and photos. Add string lights on the Cut's trees as they are lit in real life, emissive at night, with a per-tree `lights` option in the specs.
5. **Sign text.** Building-name lettering, street-name signs, wayfinding and info boards should show real wording (SDF or canvas text). Landscape specs and hero models get `text` fields (hero models have SIGN_<n> objects with a "text" property). Agents fill in the wording from imagery.
6. **Expand the map** to the main campus (Hunt Library, CFA, Baker/Porter, Doherty/Wean, Gesling, the Cut, the Mall). The current AOI is ±250 m around Tepper; the lidar tile reaches about x −430…+568, y −640…+360. Then run more buildings and landscaping areas there.

## Phase D: make it a game (user request 2026-12-01 ~23:15)
Order follows dependencies. D1 runs first, in parallel worktrees (`tools/workflows/phase-d1.js`).

**D1: foundations**
1. **Third-person avatar.** The player is a 3D character in a CMU hoodie and jeans, modeled, rigged and animated in headless
   Blender (idle, walk, run, jump, fall; swing and drive poses come later). Add a third-person camera that never clips
   through walls, with V to toggle first/third person. Name entry on the loading screen is optional (stored locally), and
   the name floats above the head.
2. **Minimap.** A corner map drawn from our own data (footprints, roads, paths, the Cut), with a player arrow, other players
   and landmark labels. M opens a full map.
3. **Multiplayer.** A Node WebSocket server (`server/`) for one shared world:
   - position, animation state and name sync at 10–20 Hz, with client interpolation;
   - join and leave, rate limits and input validation;
   - a persistent shared-state store, which the fence will use.
   Runs locally with `npm run server`. Public hosting (e.g. cmusim.com) is a later step and needs the user's go-ahead
   (domain, host, cost).
4. **No clipping + the walking experience.** Audit every collider (heroes, procedural buildings, landscape, bridges) and add
   collision substeps so fast movement can't tunnel through walls. Steps, slopes and stairs feel right. Walking under
   Purnell (the drama building beside the Cut) and other covered passages works, with ceilings. Add small touches to the
   feel of walking.
5. **CMU banners.** Lamp-post and building banners as seen in real photos of campus, added to the landscape specs with a
   banner object kind. Generic red/plaid styling with text; no copied logos.

**D1 status (integrated 2026-12-02):** 1 avatar done, 2 minimap done, 3 multiplayer done (local only; hosting waits
for the go-ahead), 4 no-clipping partial (see below), 5 banners done. Wired through `src/app/social.ts` and `src/main.ts`.
Run multiplayer locally: `npm run server`, then open `/?server=ws://localhost:8787` in two tabs.
D1 follow-ups:
- Walking: the walk audit now also flies at normal speed (25 m/s) at 60 % and 85 % of each hero's roof height
  (`flyroof`), which found roof and upper-floor crossings at 18–25 m/s too, not only at 75 m/s. Fixed: the collider
  budget went from 8k to 16k and Scott, Hamburg, Gates, Tepper, Hamerschlag, Newell-Simon, Doherty, Wean and Morewood
  Gardens were re-packed (`hero.mjs export`, `pack --glass-id`, `manifest`, `build_buildings.py`; visual meshes
  unchanged); flying no longer rides a lidar cliff in the terrain up through the slab built over it (Scott's south
  light well). Hero runs at 25 m/s (fly, flyroof) went from 27 crossings to 4; the full audit (5,232 runs) fails 8: 1 tunnel at the west end of the Forbes bike-lane
  bridge (-73.1, -45.1, run), and 7 visual crossings at roof edges and parapets: Hamburg's east parapet at 20 m
  (still collapse-decimated: 26k triangles after relief), Newell-Simon, Hamerschlag and E-Tower 1 each at 25 m/s, and
  Tepper, Doherty and E-Tower 1 each at 75 m/s. All covered passages pass (Purnell arcade, Gates undercroft,
  Pausch bridge underpass). Grass draws on top of the Purnell arcade slab. Smith, Cyert, Warner and Walking to the Sky
  were not re-packed (they audit clean). The hero-building SKILL.md still describes the old box collider.
- Avatar: swing and drive are placeholder poses (D2); one hair style; the far figure ignores skin/hair variants; first
  person shows the headless body when looking down; thin landscape colliders (lamp posts) briefly pull the camera in.
- Minimap: one static-build slice still takes up to ~150 ms headless (ground/building path construction); full-map
  name tags can overlap landmark labels; no pinch zoom; under `?nohud` M still opens the full map.
- Multiplayer: no accounts or profanity filter; interest management is all-pairs (fine to a few hundred); no load test.
- Banners: positions from Street View bearings (±3–8 m); re-check `banner_doherty_entrance` when the Doherty hero lands;
  the sway isn't visually proven.
- No real-GPU bench since D1 (headless only): run `?bench=low,medium&perf` on the 4750U and check the avatar's cost.

**D2: play**
6. **Web-swing traversal.** Spider-Man-style: fire a rope or web at buildings and trees, then pendulum physics with
   momentum, release and chaining, using the usual game controls.
7. **Buggy.** Spawn or enter a CMU buggy: a low, small, torpedo-shaped racer. The design comes from real photos (the driver
   lies prone and the buggy sits a few centimetres off the ground). Gravity-roll physics, with steering and a brake.
8. **The Fence.** The famous painted fence on the Cut, as a global shared object. Any player can spray-paint it, and the
   paint is stored and synced by the server.
9. **Buggy race route + race mode.** The real Sweepstakes course through Schenley Park (Tech St, Schenley Dr, Frew St, the
   Chute, the hills). This needs the map extended to cover the course. Add race mode: join a race, start gates, a
   timer/leaderboard and checkpoints.

**D3: launch**
10. **Cinematic launch video.** Scripted camera paths at sunrise and sunset showing campus, the Cut, the Fence, buggies,
    Walking to the Sky and the heroes. Frames are captured on the real GPU and encoded with ffmpeg.

**D2/D3 status (integrated 2026-12-02):** 6 web swing done, 7 buggy done, 8 the Fence done (shared paint needs the
server; offline it stays local), 9 race course + mode done, 10 cinematic tooling done (the final video still has to be
captured on the real GPU). Wired through `src/app/play.ts`; the key map is `docs/CONTROLS.md`. The AOI now runs south to
y −780 (Schenley Park, the whole course). End-to-end check: `node scripts/play-check.mjs --port <p> --out <dir>`.
At merge: play-check 23/23 (two clients through a memory-only server); package tests swing 15/15, buggy 12/12, Fence
7/7, race 11/11, cinematic 25/25, server 15/15; walk audit 5,718 runs, 12 failing (the known Forbes bike-lane bridge
tunnel, the known Panther Hollow parapet walk, and 10 roof-level fly crossings: Hunt 2, E-Tower 2, Hamerschlag,
Newell-Simon, Doherty, Baker, Hamburg and Tepper 1 each); the Fence's 6 landscape runs are clean; main chunk 1,051,817 B.
Re-verified on main with 23 heroes (after CFA and Margaret Morrison): play-check 23/23 (75 programs at ready, none
later); package tests unchanged; walk audit 5,999 runs, the same 12 failing, CFA (150 runs) and Margaret Morrison (178)
clean; main chunk 1,051,817 B. The d2-* worktrees and branches are removed.
D2/D3 follow-ups:
- `npm run test:server` failed once in four runs (an `assert` of `true`, right after the Fence suite had run) and
  passed 15/15 on every rerun; find the timing-dependent check.
- Launch video: render it on the 4750U from the main checkout (`npm run build`, then
  `node scripts/cinematic/capture.mjs --serve preview --port 4173 --gpu --encode`, and again with `--cut vertical`);
  try `--ssaa 1` first. Cloud detail is frame-order dependent below ultra; ultra (the render preset) is exact.
- Swing: the held-button run off Tepper's roof touches the quad lawn once against Tepper's real hero collider; the rope
  doesn't wrap around corners; no wall-running; big sideways pivot offsets make the web's angle differ from the swing;
  no sound. Remote webs show while the rope is attached (not while a web is flying).
- Buggies: walking players pass through parked buggies (not in the ColliderSet); parked buggies are local only (only
  driven ones show to others); no sound; liveries' chevrons are blocky. Race buggies: pushers are forces, no pusher
  characters.
- Fence: it stands on lawn; add an ~18.5 × 3 m gravel surface around it (centre (174.45, −306.75), bearing 105.2°) to
  `data/landscape/the_cut.json`. 7 posts is a best fit. While spraying, the pending-stroke image rebuilds every frame
  (cost on the iGPU unmeasured). Night view is dark. No can model in the hand. Offline paint is replaced by the
  server's on reconnect. Admin repaint / rollback need `FENCE_ADMIN_TOKEN` on the server.
- Race: online countdown skew is about one-way latency; course furniture shows every day; elevation gains on the
  steepest hills come out 1–2 m under the published numbers (DEM smoothing).
- Map: the Panther Hollow Bridge deck reaches outside the new terrain grid (walk audit: a parapet walk falls off at
  (−105, −878)); clip bridges to the AOI or extend the grid. Terrain + data fetched at load grew 3.25 → 3.89 MB.
- Real-GPU bench after D2 (headless only so far): check the Fence's paint passes, the race markers and the buggy
  draws at low / medium on the 4750U.

## From the perf-pass verifiers (2026-12-01 ~07:30)
- **Re-pack every hero with the kit** (scripts/hero.mjs / the hero-building skill): CIC, TCS, Hamburg, Gates+Hillman and
  Newell-Simon (and the lanes still running) were exported the old way, with no SHADOW_/COLLIDER_ proxies, so shadows and
  collision use the full geometry, which is over the per-hero budget. Also move the CIC from overrides.json to data/heroes/cic.json.
- Quality switches still compile ~30 programs (stalls of 3–6 s warm, up to 30 s on a cold cache); warmup() needs the presets.
- Blank frame at quality=high at the Forbes spawn: NaN in the ground shader's CM_DETAIL 2 path, spread by bloom.
- Bench misses compiles that land after its warm-up window; GPU-bound frames stutter in two bands (~18 ms, then ~1 s stalls).
- ARCHITECTURE.md is stale (18 "Planned" entries now exist); the 'cmusim:warmup' event isn't dispatched when pipeline.warmup exists.
  (Fixed by the perf-pass fix round, 10:00: blank frame, warmup event, ARCHITECTURE, CIC manifest, Tepper+TCS on the kit.)
- Still open after perf-pass: the kit's box colliders fill doorways and sidewalks on CIC and Hamburg, so it needs better
  simplification for non-convex parts. Then re-pack CIC, Hamburg, Gates+Hillman, Newell-Simon and Purnell.
- Lidar tree t396 stands in the Forbes Ave roadway about 5 m in front of the default spawn: filter lidar trees inside carriageways.
- In front of the Morewood E-Tower on Forbes (~165, -22) an unnamed OSM building way/1001793197 renders as a plain ~3 m
  procedural box. Check imagery: if it is part of the E-Tower (UHS vestibule/ramp enclosure), model it in the E-Tower hero
  and add it to hideProcedural; if it is a separate structure, give it a proper override (height/colour/roof).
- Walking to the Sky: its 9 base uplights don't glow at night (archLighting only lights building footprints). Add
  standalone-sculpture lighting (an emissive light ring plus a pooled spot/point light up the tube) in src/render. Also
  regenerate public/data/buildings.json so the sculpture's note and metrics match e905b4d (the next hero integration does it).
- Scott Hall, north side (Hamerschlag Dr viewpoint, x -100.9 y -193.1, heading 200): two big plain grey blocks sit in front of the
  base, and a tree's branches poke through one of them. Check whether they are leftover procedural parts (missing from
  hideProcedural), landscape retaining walls at the wrong height, or the north service yard modelled too crudely; also the
  lidar tree inside the block.
- ~~One unnamed shadow-depth program compiles after load~~ Fixed in the D2 integration: it was the hero shadow proxies'
  depth variant (positions only, double-sided). three keys the shared depth material's program on the caster that
  happens to trigger a re-key (the skinned avatar), not on normals, so the proxy variant compiled the first time a proxy
  drew right after the avatar. `RenderPipeline.warmShadowDepth()` now re-keys per caster, so every variant compiles in
  the loader (headless: 73 programs at ready, none later at the Fence, where it used to appear). Re-check the
  ~275 ms frames on forbes/aerial-orbit at low on the real GPU.
- Re-pack CIC, Gates, Hamburg and Newell-Simon with `--glass-id` to drop their one-time 20–30 ms glass classification on
  first stream-in.
- Trees intersecting hero geometry: lidar trees stand inside Margaret Morrison's arcade and poke through it, and through
  a block at Scott Hall's north side. Systemic fix: when a hero is integrated (or in build_landscape), drop or flag lidar
  trees whose trunk is inside the hero's visual footprint/collider (with an allowlist for real courtyard trees). Audit
  every hero once.
- main.ts uses deprecated THREE.Clock (switch to THREE.Timer). Production hook for characters is documented only, not coded.

## Known gaps / ideas
- Landscape schema still lacks: dumpsters, gate arms, standpipes, court nets, pavement arrows/symbols, stepped terrain for vertical retaining walls.
- Overlaps to reconcile: west_tcs_field ↔ tepper_quad on the football field; morewood ↔ forbes_corridor signals at the Forbes/Morewood corner.
- Wire per-building `lighting` options (floor height, spacing, colour) from `data/overrides.json` through `build_buildings.py`.
- A third leftover agent worktree folder in the parent `code` repo (`.worktrees/agent-ab2ab2a769f7075c0`) is empty but was locked by a process; delete it.
- Battery lid action was set to "Do nothing" for the overnight run; set it back to Sleep afterwards.

## Launch video follow-ups (2026-12-02)
- Race course data past the Chute apex runs over the grass beside Frew St instead of the road; fix the course line/hay bales/barriers (the video ends that shot at the apex).
- Avatar has no spray animation (painter only walks + mist); swinger plays 'fall' between webs.
- Dusk aerial: a cluster of very bright lamp glows near the frame centre.
- A stylised red tree crown clips the left edge of the Mall shot early on.
- Render the vertical 9:16 cut (defined in shots.json, not rendered). Outputs live in code/2026/cmusim-media/launch-2026-12-02/.
