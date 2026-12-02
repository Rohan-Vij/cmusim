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
- main.ts uses deprecated THREE.Clock (switch to THREE.Timer). Production hook for characters is documented only, not coded.

## Known gaps / ideas
- Landscape schema still lacks: dumpsters, gate arms, standpipes, court nets, pavement arrows/symbols, stepped terrain for vertical retaining walls.
- Overlaps to reconcile: west_tcs_field ↔ tepper_quad on the football field; morewood ↔ forbes_corridor signals at the Forbes/Morewood corner.
- Wire per-building `lighting` options (floor height, spacing, colour) from `data/overrides.json` through `build_buildings.py`.
- A third leftover agent worktree folder in the parent `code` repo (`.worktrees/agent-ab2ab2a769f7075c0`) is empty but was locked by a process; delete it.
- Battery lid action was set to "Do nothing" for the overnight run; set it back to Sleep afterwards.
