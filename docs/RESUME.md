# Resume after reboot (paused 2026-12-01 ~14:30)

Paused because the AMD GPU driver broke (Device Manager error 31, then 43 after disable/enable; Blender EEVEE
crashed in `DRW_gpu_context_create`). Everything below is on disk/committed. Check the GPU first:
`Get-CimInstance Win32_VideoController | Select Name, Status` must say **OK**. Then do a tiny EEVEE render.

Workflow run caches (resumeFromRunId) belong to the old session and may not survive; the steps below restart
cleanly without them.

## 1. FPS cuts (user's picks; highest priority — the user wants smoother flying and coloured far buildings)
Script: `tools/workflows/fps-cuts.js` (BASE defaults to `main`). Package branches/worktrees in `../.cmusim-wt/`:

| package | branch | state |
|---|---|---|
| shadows | fps/shadows a8123f9 | done (throttled per-cascade atlas, major-only casters at low/medium) |
| lean-shaders | fps/lean-shaders ddc52b2 | committed; agent hadn't reported, so re-check acceptance |
| vegetation-far | fps/vegetation-far 2999b6b | committed (impostors, no plants at low, skip plants+grass when flying); re-check |
| sky | fps/sky 9c11b2a | committed (panorama bake at low/medium + flying); re-check |
| hero-far | fps/hero-far 11e1b1d | WIP commit (LOD1 shell from visual geometry in proxies.ts); finish + check far-block/terrain whiteness |

To finish: run the fps-cuts workflow again. Each package agent will find its existing worktree/branch; tell them (edit the
PKGS prompts or add a line to SHARED) "your branch already has work from a previous run: review it, finish it, don't
start over". Then integrate + real-GPU before/after bench (needs a healthy GPU). Base for "before" = bcb38b5.
Extra worktrees `fps-*-base`, `verify-baseline`, `verify-regression`, `verify-foliage-old` are scratch; remove with
`git worktree remove --force`.

## 2. Buildings (model-buildings workflow, `tools/workflows/model-buildings.js`)
In the sim (committed): CIC, TCS, Hamburg, Gates+Hillman, Newell-Simon, Purnell, Cyert, Warner (+ Tepper, Walking to the Sky).
- **Smith Hall**: fixes + export + pack done; `data/heroes/smith_hall.json`, `public/models/smith_hall.glb` and a regenerated
  `public/data/buildings.json` exist UNCOMMITTED in the main checkout (the integrate step was interrupted). Finish: probe load,
  stepped collision walk, eye-level shot, then commit "Hero building: Smith Hall (hand-built, lidar-verified)" with
  blender/reference/smith_hall/**, the manifest, the glb, buildings.json (and qa_report.md).
- **Morewood E-Tower**: massing + facades + review done (REVIEW.md); next fix/export.
- **Morewood Gardens**: massing done, facades in progress (.blend saved).
- Queue: Scott (relation/13441031; hide way/1444791398 too), Wean (relation/21724639), Doherty (way/27574545),
  Hamerschlag (way/27551077, domed tower), Roberts (way/27590641), Cohon UC (way/27574394).
Relaunch with args like the 13:00 run (see OVERNIGHT_PLAN status log): E-Tower "skip to fix/export", Gardens "continue facades".

## 3. Phase C
All 6 packages are merged on main. Only its final verify (features + regression) was interrupted. Optional: a single
verify agent pass over main (The Cut night shot with string lights, sign text, feedback tool G-key flow, curbs).

## 4. Housekeeping
- Dev server: `npx vite --port 5173 --strictPort` (was stopped by memory pressure).
- Render lock: 3 slots (`scripts/render-lock.mjs`); stale holders clear by pid automatically.
- Memory: ~14 vite servers per wave of agents adds up; free RAM dropped to 425 MB once. Keep Wallpaper Engine/Discord closed.
- Battery lid action: set back to Sleep when done with overnight runs.
- Delete `bash.exe.stackdump` (junk) and the empty `code/.worktrees/agent-ab2ab2a769f7075c0` folder.
