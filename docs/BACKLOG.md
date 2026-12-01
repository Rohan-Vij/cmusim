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

## Known gaps / ideas
- Landscape schema still lacks: dumpsters, gate arms, standpipes, court nets, pavement arrows/symbols, stepped terrain for vertical retaining walls.
- Overlaps to reconcile: west_tcs_field ↔ tepper_quad on the football field; morewood ↔ forbes_corridor signals at the Forbes/Morewood corner.
- Wire per-building `lighting` options (floor height, spacing, colour) from `data/overrides.json` through `build_buildings.py`.
- A third leftover agent worktree folder in the parent `code` repo (`.worktrees/agent-ab2ab2a769f7075c0`) is empty but was locked by a process; delete it.
- Battery lid action was set to "Do nothing" for the overnight run; set it back to Sleep afterwards.
