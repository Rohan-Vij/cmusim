# Overnight execution plan (2026-11-30 → 2026-12-01 09:00 PST)

The source of truth for the unattended run. `docs/BACKLOG.md` lists *what* to do; this file says *how, in what order,
who owns which files, and what "done" means*. The lead (main session) keeps it updated as phases finish.

## Ground rules (all agents)
- Renders: one machine-wide lock with 3 slots (`scripts/render-lock.mjs`). Every headless shot, Blender render and
  real-GPU Chrome session holds a slot. Never measure fps headlessly. Test game logic by stepping it in code (`scripts/probe.mjs`).
- Parallel code agents work in **worktrees of the cmusim repo** (`git -C <repo> worktree add ../.cmusim-wt/<id> -b <branch> main`,
  with a node_modules junction to the main checkout). Never use the harness `isolation: worktree`: it clones the parent `code` repo.
- Each code package owns an explicit file list. Shared integration points (`src/main.ts`, `src/data.ts`, `index.html`) are edited
  by the integrator only; packages expose functions instead.
- Commits: clear messages, no AI mentions. Keep `tsc --noEmit` and `npm run build` green.
- Data agents (landscape specs, hero buildings) never edit shared outputs (`public/data/*`, `data/overrides.json`). The lead or a
  serialized integrate step rebuilds and commits those.

## Phase A: perf-pass (running)
Profile → plan → packages → integrate → verify. When it finishes, the lead reads its verdicts, fixes anything blocking, and
records the new architecture (manifest? chunking? entity loop?) under "Architecture after perf-pass" below.

## Phase B: hero buildings (starts when perf profiling ends; runs all night)
`tools/workflows/model-buildings.js`, 3 lanes, in the order listed in BACKLOG.md. Each building goes massing → facades →
review → fix/export → serialized integrate.
Done means: lidar tolerant IoU ≥ 0.97, roof median ≤ 0.15 m, p95 ≤ 1.0 m, model-only beyond 1 m = 0, REVIEW.md high/medium
defects fixed, glb loads in the app, a collision walk stops at a wall, and one eye-level screenshot looks right.

## Phase C: code packages (after perf-pass merges; in parallel worktrees)
| # | Package | Owns (adjust to the post-perf architecture) | Done means |
|---|---|---|---|
| C1 | Feedback tagging tool | `src/debug/feedback*.ts`, `vite.config.ts` (dev endpoint), `data/feedback/`, `tools/skills/triage-feedback/` | In-app: aim + key → highlight + identify any mesh (building part, landscape object id, tree id, model mesh, terrain), comment box, saved to `data/feedback/*.jsonl` through the dev server (download fallback). A probe test creates and exports one entry. The skill reads the entries and proposes or makes fixes. |
| C2 | Ground transitions + curbs | `src/groundcover.ts`, ground shader chunk, `pipeline/build_ground.py` | Anti-aliased surface edges at any angle (sidewalk/road/grass/paths), finer near the camera. Continuous curbs with rounded returns and ramps at crosswalks. Before/after screenshots at 3 spots (Forbes at Tepper, the Morewood corner, an angled path on the quad). |
| C3 | Foliage budget | plant scatter + grass modules only | Measurable fps gain on the real GPU at low/medium. Trees untouched. |
| C4 | The Cut | `data/landscape/the_cut.json`, sculpture asset (Blender, headless) + string-light feature in the tree renderer | The sculpture at its lidar-verified position. Night shot shows the string-lit trees on the Cut. |
| C5 | Sign text | text rendering module, the `text` schema field, SIGN_<n> support for hero models | Named signs show real wording. A spot check of 5 signs matches imagery. |
| C6 | Map expansion | `pipeline/config.py` (AOI centre + size), `pipeline/rasters.py`, terrain chunking if not already done by perf-pass | AOI covers the main campus. `npm run data` is clean. Load time and fps are within the perf budget. |

C6 runs after C2 (both touch ground generation). After C6 come more building lanes and landscape areas for the main campus.

## Architecture after perf-pass
Phase A finished at ~10:00 (run wf_5bccbbe6-430; regression re-verify on 28ddc8b passed). See ARCHITECTURE.md (strict
`npm run check:arch` passes). In short:
- Heroes: one manifest per building in `data/heroes/<slug>.json`. HeroManager streams LODs; per-source collider BVHs build in a
  worker. Kit (`scripts/hero.mjs`, `tools/skills/hero-building`): export with SHADOW_/COLLIDER_ proxies → pack → manifest
  (refuses unpacked models unless `--allow-unpacked`). Lidar thresholds live in `blender/scripts/kit/common.py`.
- On the kit: Tepper (shadow 892 / collider 6,436 tris), TCS, Warner onwards. Not yet: CIC, Hamburg (kit box colliders block
  doorways/sidewalk, so they stay on the old export), Gates+Hillman, Newell-Simon, Purnell.
- Render: lazy chunks for debug, SMAA/GTAO, perf tools; main chunk 1,030 kB (budget 1,058 kB). `warmup()` dispatches
  `cmusim:warmup`. NaN guard in ground bump + bloom/output.
- Real-GPU fps (before → after): low 21 → 48, medium 11 → 23; cold load 143 s → 14 s.

## Status log
- 23:45: perf-pass running (profiling). Blender helpers and the model-buildings workflow committed. Backlog written.
- 01:00: 4/5 profilers done (GPU profiler still measuring). model-buildings launched early at the user's request (run
  wf_c92f56f7-262, 17 buildings, 3 lanes). GPU profiling numbers may come out slightly pessimistic because of the concurrent load.
- 02:05: perf-pass is implementing 6 packages in parallel: vegetation, hardscape-tiles, heroes-collision, load-path,
  hero-kit-docs, shell-tooling-crowd. Buildings: CIC and TCS Hall facades done (in review), Hamburg in its facade pass.
  Progress renders are sent to the user at each milestone (scripts/progress_shot.py).
  Note: C2 (ground transitions) and C3 (foliage) must build on whatever hardscape-tiles / vegetation land.
- 05:20: perf-pass merged 8 packages (render-core, shading-tiers, vegetation, hardscape-tiles, heroes-collision,
  load-path, hero-kit-docs, shell-tooling-crowd); its integration and verification are still running. New: hero manifests
  in data/heroes/<slug>.json, HeroManager LOD streaming, ARCHITECTURE.md, a hero-building skill. Buildings: CIC integrated
  (e613377, via overrides.json, predates the kit; migrate it to data/heroes/cic.json), TCS Hall registered via a manifest,
  Hamburg exported.
- 06:55: buildings in the sim: CIC (e613377), TCS Hall (eac0740), Hamburg Hall (5f25827). Gates+Hillman exported
  (integration queued), Newell-Simon in fix/export, Purnell in facades. perf-pass: 2/3 verifiers done; the real-GPU perf
  verifier has run 70+ min. Phase C launched anyway (wf_86668fb9-371, 6 packages in worktrees: feedback, ground-edges,
  foliage-budget, the-cut, sign-text, map-expand) to use the remaining night.
- 08:55: 5 campus heroes in the sim: CIC, TCS, Hamburg, Gates+Hillman (9fa8751), Newell-Simon (25f5509). Purnell exported
  (integration queued), Cyert in facades, Warner massing done. perf-pass verdicts: real-GPU fps at low 21→48, medium 11→23,
  cold load 143 s→14 s; open issues are in BACKLOG (shader compile stalls on quality switch, a NaN blank frame at high,
  heroes need re-packing with proxies); its fix round is still running. Phase C: packages still building.
- ~10:45: perf-pass done (see "Architecture after perf-pass"). Phase C: all 6 packages merged into main (a2852ab..26c4161),
  verify running. Heroes in sim: + Cyert (3760c2e), Warner (68e2bff); Walking to the Sky shipped with the-cut.
  User reports lag (esp. flying) and white far buildings. Launched fps-cuts (wf_0f372e75-994) from main bcb38b5 with the user's
  picks: shadow throttle + no plant casters, lean shaders at low/medium, tree impostors + no plants/grass at low and while
  flying, cheap cloud dome, coloured far hero shells (cause: LOD1 shell baked from the colourless SHADOW_ proxy).
- ~11:05 PAUSED at the user's request (machine hibernating). Stopped: model-buildings wf_c92f56f7-262 (Smith in fix/export,
  Morewood E-Tower in facades, Morewood Gardens started), Phase C wf_86668fb9-371 (all 6 merged; was in verify), fps-cuts
  wf_0f372e75-994 (5 packages mid-build in .cmusim-wt/fps-*, uncommitted work lives in those worktrees). Resume each with
  Workflow({scriptPath, resumeFromRunId}); finished agents replay from cache, interrupted ones restart and find their worktree.
- Resumed after hibernate. Killed ~14 orphaned agent vite servers + 2 headless shots (free RAM 2.0 → 4.6 GB). fps-cuts and
  Phase C resumed from cache. model-buildings could NOT resume (cache keys missed from Gates onward, it began re-modeling
  finished buildings; stopped within a minute, no files touched). New run wf_cb051c80-022 with only the remaining buildings:
  Smith (skip to fix/export), E-Tower (continue facades), Gardens (continue massing), Scott, Wean, Doherty, Hamerschlag,
  Roberts, Cohon UC. Monitor now also alarms when free RAM < 1.2 GB.
- ~22:10 paused for hibernate. FPS cuts merged + integrated (baa2e25); its integrate agent's final checks and the real-GPU bench were interrupted (resume wf_b68f709e-bae). Buildings: Smith (3fea205), E-Tower (10181c4) in; Gardens facades and Scott massing in progress (resume wf_56a8fba5-2a8). Walking to the Sky rebuild: agent stopped mid-way; its new build.py/figures.json (30.4 m pole, 75 deg, bearing 152, 7 walkers + 3 onlookers) and .blend are uncommitted on disk; restart a fresh agent from them (export, verify, shots, commit).
- 2026-12-02 ~07:15 paused for hibernate. main: Phase D1 integrated (60941e1) + verify fixes (448ef42..72e6335); fps cuts; heroes now 21 (+ Porter 536a862, Baker 7bcfdd1, Cohon UC 8ecac8b, Hunt Library 1c2a0e1). Phase D2/D3 integration is committed on branch d2/integrate (30ff437, 6c9b008, 765f21a; worktree .cmusim-wt/d2-integrate, clean) but NOT merged into main yet; its play-check was running. Resume phase-d (wf_40b88ee2-be0) from cache: integrate D2/D3 should continue from d2/integrate, then cinematic capture + verify. Buildings: resume model-buildings wf_da7f07a2-541 (CFA, Margaret Morrison, Posner in progress; then Scaife onwards).
- 2026-12-02 ~10:30 paused for the user's meeting. Heroes: 23 (+ CFA 5e1a1d0, Margaret Morrison b9b1221). Phase D2/D3 integration is on main (30ff437..4dcf413 + merges of new heroes); the integrator's play-check, the cinematic capture and final verify are left: resume phase-d (wf_40b88ee2-be0) from cache. Buildings: RELAUNCH model-buildings with the remaining list (Posner was in massing; then Scaife onwards) — don't resume (see memory). Tree-in-hero clash agent stopped before committing; restart it fresh.
- 2026-12-02 ~16:45 paused for hibernate. Heroes in the sim: 32 (latest FMS 18babcc). Stopped mid-way, to restart fresh after resume:
  * buildings: RELAUNCH model-buildings with the remaining list (West Wing, Resnik, Donner were in progress, then Stever, Mudge, Henderson, Boss, McGill, Scobell, Welch, Hamerschlag House, Fifth & Clyde, MM Apartments, East Campus Garage, Alumni House); after each integration run tree_hero_clash --fix.
  * race callouts + path guidance: UNCOMMITTED work in the main checkout (src/race/hud.ts, index.ts, session.ts, src/ui/minimap.ts, data/race/NOTES.md, docs/CONTROLS.md, ARCHITECTURE.md); a new agent should review it and finish.
  * night fix (window pop-in on hero LOD1 shells + too-dark nights): worktree .cmusim-wt/nightfix (branch nightfix), just started; restart.
  * low-preset fps ranking (measure only, real GPU): not started; hypothesis trees > hero geometry > shadow redraws.
  * hosting: plan proposed (Cloudflare Pages + Fly.io mp.cmusim.com); waiting on the user's accounts/registrar answers.
