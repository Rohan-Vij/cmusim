# Alpha Phi House (`greek_house_27630033`, OSM way/27630033): independent review

Pass 3, 2026-12-03, by an agent that did not build the model. This replaces the earlier same-lane self-review; its
fixes (sill z-fight, name, sign size) are kept and listed at the end. The model and the .blend were not modified.

Frame: grid G as in NOTES.md (`u = x cos + y sin`, `v = -x sin + y cos`, cos 0.91636, sin -0.40035). World x/y are
given where useful.

## Evidence

- `node scripts/hero.mjs verify greek_house_27630033` (no waiver): roof median 0.04 m, p95 0.16 m, bias -0.04,
  0 model-only cells, 71 lidar-only cells, `iou_lidar_tolerant` 0.9015 → **exit 2 on the IoU gate**, as expected. The
  export must keep using `--accept-iou` with the waiver (already in the manifest `metrics.iouWaiver`).
- `node scripts/hero.mjs stats greek_house_27630033`: ok. 7,162 tris, 48 objects, 8 materials, glass naming ok,
  `SIGN_1` ok, SHADOW 280, COLLIDER 5,624. `hero/pack.json` ok: 8 meshes / 8 primitives, 7,150 tris, 241 kB.
- `renders/review/indep_audit.py` → `indep_audit.txt`: per-object bounds in grid G, true coplanar-overlap test
  (a face's interior points inside a coplanar, same-facing face of another object), open edges.
- `renders/review/orbit.py` (render_view.py settings, WORKBENCH, `--hide-ref`): `top.png`, `obl_{N,NE,E,SE,S,SW,W,NW}.png`
  (62 m orbit, 34 m up), straight elevations `elev_S.png`, `elev_W.png`, top close-up `top_deck.png`, and pano-position
  views `sv_n_h140*.png`, `sv_n_h132_f20.png`, `sv_w_h98.png`, `sv_s_lot.png`.
- Raw lidar points `src/_uv.npy`, probed along the wing's N edge.
- Google Maps viewed only (nothing saved), inside a `render-lock.mjs` slot: 3D top-down and obliques from the N; Street
  View Apr 2023 pano `m7FAWmiFNn91NBBHNvdQLw` (Morewood Ave, NW of the house, headings 132–204) and the 1079 Morewood
  Ave pano (heading 98); Nov 2020 parking-lot pano (heading 24). Note: the Maps `fov` URL value is the *vertical*
  field of view, so pano-matching renders need lens ≈ 0.5 × that of a horizontal-fov match.

## Scorecard (1–5)

| Aspect | Score | Justification |
|---|---|---|
| Scale & placement | 5 | Roof residual median 0.04 m, p95 0.16 m, 0 model-only cells. Model max z 27.06 vs DSM 27.25 (stack smear). Coping, chimney and bulkhead heights fit the 3D mesh. |
| IoU / lidar fit | 3 (waived) | 0.9015 < 0.95 gate. The waiver's cell list (NE / SW trees, shrubs, W hedge, deck furniture) is plausible. One real massing miss is hidden inside the 1 m tolerance (defect 1). |
| Massing | 4 | Plan, N wing with the 0.6 m step at v 137.3, raised wing-N parapet, S chimney, W bulkhead with sloped glazed top, two hooded vents: all match Google 3D top-down. Missing: a full-height recess in the wing's N face (defect 1). |
| S face (parking lot) | 5 | Matched window by window against the Nov 2020 pano: 4 + 4 windows per floor either side of the chimney on floors 1–3 (the two narrow ones behind the exhaust hoods included), narrow stair lights at both ends, basement louvre / 3 glass-block / louvre W of the chimney and louvre / 3 windows / small window E, two galvanised hoods with meter boxes. |
| W end + wing W face | 4 | Apr 2023 pano matches: blank brick W end, "ΑΦ" stacked 0.5–1.4 m from the N corner at about z 19–21.5 (model 0.7–1.6 m, z 19.95–21.75), high lamp at the SW corner, brick wing face with the full-height glazed strip between brick piers (position checked), stucco infill with 2 windows per floor. Missing: the grade-level service door and its details at the S end (defect 3). |
| N side (notches, wing N face) | 3 | Stucco notch faces with 2 windows per floor are right. The deck entrance and canopy are on the wrong face (defect 2), and the wing N face is flat where it has a recess (defect 1). |
| E end | 4 | Blank brick E end and brick wing outer faces agree with 3D. Not checked at street level in this pass: no E-side pano could be reached. |
| Roof | 5 | Coping cap, wing-N parapet step, bulkhead with glazed top, two hooded vents, chimney cap, two pipes, SE box and hatch, all where the top-down 3D shows them. |
| Deck / site | 4 | Deck outline backed by flat lidar returns at z 16.20–16.30, brick plinth and white picket rails match the pano. The stair's lower end is uncertain (defect 5). |
| Ground contact | 5 | Every skin bottom 0.1–0.5 m below the lowest DEM under it. No floating sills or doors in the elevations or obliques. Deck stair lands on the lawn. |
| Model quality | 4 | Budgets well under (7.2k tris). Box UVs everywhere, 0 degenerate faces, closed massing. Material names follow the shared set. Only hidden or same-material coplanar overlaps remain (defect 7). |
| Identity / signage | 4 | Alpha Phi confirmed by the Apr 2023 pano ("ΑΦ" on the W end). `SIGN_1` text and size are right. Older "ΚΑΘ" letters on the NE notch survive in the 3D mesh only (defect 6). |

## Defects (priority order)

### High

1. **Wing N face recess missing (massing).** Raw lidar along the wing's N edge reaches v 141.1–141.3 at every u from
   236 to 250.5, except **u ≈ 242.3–244.1, where roof returns stop at v 139.45–139.50**. There are 0 returns at any
   height inside u 242.4–244.0, v 139.7–141.6, so the recess is open full height. Google 3D top-down shows the same notch
   in the coping, and a dark vertical strip (glazing) runs down it in the N oblique. The Apr 2023 pano from Morewood Ave
   shows the wing N face stepping back with a lower far section. Model: `M_Body` and `F_Wing_N_skin` (2 tris, v 141.40),
   `M_Coping_08`, `M_Parapet_WingN` and `F_Coping` run straight across. The lidar check missed it because the notch is
   2 m wide and 1.8 m deep, inside the 1 m tolerance.
   Where: u 242.3–244.1, v 139.5–141.3, z base–25.45 (+ parapet). World corners ≈ (277.9, 30.8) – (280.3, 31.8).
   Fix: in `src/massing.py`, cut the notch out of `M_Body` and split `M_Parapet_WingN` / `M_Coping_08` around it, with
   coping returns on the 3 new faces. In `src/facades.py`, split `F_Wing_N_skin` into two pieces and add 3 brick skins
   for the recess (sides facing ±u, back facing +v at v 139.5). Put a full-height glazed stair strip on the back face,
   like the W one (`MAT_GlassDark`, frames in `_WINDOW_DETAIL`), and a grade-level door if the Morewood Pl side shows
   one. Re-run verify: the notch should not change the waiver, but recheck `cells_model_only_beyond_1m`.

### Medium

2. **Deck entrance and canopy on the wrong face.** In the Apr 2023 pano (heading 132, fov 20) the dark flat canopy is at
   deck level directly under the glazed stair strip, on the wing's brick W outer face, spanning the strip and the pier S
   of it. The stucco inner corner shows no canopy above the rail. The model has `F_Canopy_Deck` (u 234.15–236.15,
   v 132.15–133.45, z 18.65–18.82) and the glazed double door (`door(W, W.s_at(235.20), ...)`, facades.py line 487)
   on the main block's N face at the inner corner. The pano also shows a wide dark glazed opening at deck level near the
   W end of the main N face (u ≈ 228–231).
   Where: real door and canopy on `WingW_Out` (u 235.65), v ≈ 138.4–140.4, sill z 16.20, canopy at about z 18.5; world
   ≈ (271.4, 32.7) – (272.1, 34.2).
   Fix: move the door to the base of the strip. Start the strip glazing above the door head (the strip now starts at
   `Z_DECK + 0.25`), and move `F_Canopy_Deck` to project W from the wing outer face over the door (≈ 2.0 m wide, 1.2 m
   deep). On `N_West`, replace the double door at u 235.2 with a deck-level window and widen or darken the glazing at
   u ≈ 228–231 to match. Update the NOTES.md "Uncertain" note.
3. **W end grade-level details missing.** In the 1079 Morewood Ave pano (Apr 2023, heading 98), the W end has a beige
   panel **service door at grade near the SW corner** (v ≈ 120.3–121.5, top about z 16.9; about 1.2 m wide), a small wall
   light just above it, a horizontal metal band at about z 17.9 across v ≈ 120.2–125.9, and a galvanised exhaust pipe
   elbow out of the wall at v ≈ 126–127, z ≈ 17–18, turning down. The model's `F_W_End_skin` is a blank 2-triangle plane;
   `F_W_End_detail` holds only the high lamp. This is the face every Morewood Ave view sees.
   Where: u 227.30 (skin plane); door world ≈ (256.6, 19.2) – (257.0, 20.3).
   Fix: in facades.py, give the W end skin a door hole (`louvre`/`door` helper, `MAT_WhitePanel` or a tan panel, frame
   `MAT_DarkBronze`). Add a small lamp box and the metal band (`MAT_MetalPanel`, 0.15 m) and an exhaust elbow like the
   S-face hoods, all in `_WINDOW_DETAIL` with `cm_collide 0`.

### Low

4. **Tree clashes (integrate step), with evidence for `--fix`.** `tree_hero_clash.py --hero greek_house_27630033`
   (read-only) reports 2 unresolved:
   - `t591` (262.0, 31.0) = grid (u 227.7, v 133.3): trunk inside the deck slab (deck outline backed by flat lidar returns
     at 16.20–16.30). The Apr 2023 panos show no tree on the deck. There is a real bare deciduous tree on the lawn in front
     of the W end's N half, S of the deck (about u 223–226, v 129.5–131). Move the tree there rather than delete it, if
     `tree_overrides.json` supports an edit; otherwise remove it with this note.
   - `t600` (271.0, 34.0) = grid (u 234.7, v 139.65): trunk on the deck 0.95 m from the wing's W face, crown 0.5 m into
     the wing. No tree on the deck in the Apr 2023 pano (heading 132): remove. This is deck furniture or an umbrella; the
     trees in that view stand on the lawn W of the plinth.
5. **Deck stair lower end (verify).** The model has one straight 18-tread flight W from the N strip's W edge
   (`ST_U` 224.0, v 142.3–143.9) down to the lawn at u ≈ 218.6. The Apr 2023 pano (heading 132–140) shows the upper flight
   in about that direction, then a landing and a second flight of about 5 steps turning N/NE onto the Morewood Pl walk.
   Google top-down shows steps at the deck's N side meeting that walk. Fix if confirmed: stop the flight at a landing
   around u 220–221 and add the short turned flight to the walk (concrete treads plus handrails in `_RAIL_DETAIL`).
6. **Old "ΚΑΘ" letters in the 3D mesh.** Google 3D (older than the Apr 2023 pano) shows letters that read like "ΚΑΘ"
   low on the stucco N face of the NE notch (u ≈ 251–255, v 132.05). This is consistent with the stale "Kappa Alpha
   Theta" pin. Do not model them without a current photo; mention them in NOTES.md "Uncertain".
7. **Duplicate coping geometry (hidden).** `M_Coping_00..13` (z 25.40–25.60, `MAT_MetalPanel`) sit under `F_Coping`
   (z 25.46–25.97), and `M_Coping_08` lies wholly inside `M_Parapet_WingN`. Their coplanar outer faces overlap
   `M_Body` brick (5 cm strips) but are covered by the facade skins (0.10 m proud) and the `F_Coping` cap. They are
   invisible at runtime and cost about 168 tris. Optional: drop the massing coping ring once the facade cap exists, but
   keep it in the SHADOW source if it matters there.
8. **Sign style (integrate, shared file).** The letters are lilac / pink with a white outline. If the default text
   colour reads wrong in the app, the integrator should add a `data/signs.json` entry for `greek_house_27630033` /
   `SIGN_1`. A lane must not edit that file.

## Already fixed by the earlier self-review (kept)

- Sill tops lifted 5 mm (`SILL_UP`) off the reveal floor: no sill z-fight in the elevations.
- Name corrected to Alpha Phi (manifest `name` "Alpha Phi House"; the Apr 2023 pano confirms it).
- `SIGN_1` reduced to 0.9 × 1.8 m; the measurement above agrees within about 0.2 m.

## Not checked

- E end and the wing's E outer face at street level (no pano reached; 3D only).
- Contents of the wing N recess at grade (door or not) from Morewood Pl.

## Fixes after review (export pass, 2026-12-03)

All fixes are scripted: `src/massing.py` and `src/facades.py` (re-run facades.py, which re-execs massing.py). Check
renders are in `renders/fix/` (`notch_n`, `notch_top`, `deck_door`, `w_end`, `stair_nw`, `top`).

| # | Defect | Fix |
|---|---|---|
| 1 (high) | Wing N recess missing | `NOTCH_N = (242.30, 244.10, 139.50)` is cut into `FOOT` (re-probed in `_uv.npy`: roof returns stop at v 139.3–139.5 for u 242.3–244.1; 0 inside). The wing N parapet is split into `M_Parapet_WingN_W` / `_E`. Facades: new walls `Wing_N_E`, `Notch_E`, `Notch_Back`, `Notch_W`, `Wing_N_W` (brick). The recess side skins rise to the parapet over its last 0.5 m, and the `F_Coping` cap returns round all three faces. `Notch_Back` carries a full-height glazed stair strip (1.0 m, same detail as the W one). No grade door: the Morewood Pl side at grade was not seen. |
| 2 (medium) | Deck door / canopy on the wrong face | The double door on `N_West` u 235.2 is gone. A glazed single door now fills the foot of the `WingW_Out` stair strip (z 16.20–18.40, strip glazing above it with a transom bar), with `F_Canopy_Deck` (dark bronze, v 138.4–140.4, 1.2 m deep, z 18.50–18.67) moved onto `FACADE_W`. `N_West` gets a row-1 window at u 235.2 and a 2.9 m sliding patio door at u 228.2–231.1 (deck level to the row-1 head) in place of the row-1 window at u 230.6. |
| 3 (medium) | W end grade-level details | `W_End` gets a beige panel service door at v 120.3–121.5 (grade + 0.05 to z 16.90, dark frame, panel rails, handle), a small wall light above it, a 0.15 m metal band at z 17.85–18.00 over v 120.2–125.9, and an exhaust elbow (wall flange, horizontal 8-gon stub, down leg) at v 126.5. Detail is in `_WINDOW_DETAIL` (`cm_collide 0`). |
| 4 (low) | Tree clashes t591 / t600 | Not a lane change (`data/tree_overrides.json` and `public/data/trees.json` are shared). For the integrator: move t591 to about grid (224.5, 130.3) = world (257.9, 29.1) if an edit is supported, else remove it; remove t600. Evidence is in defect 4 above. |
| 5 (low) | Deck stair lower end | The upper flight now stops after 12 risers (0.174 m) at a 1.6 m landing (u 219.1–220.7, z 14.11). A 5-riser flight turns N from it down to the lawn at z 13.27 (DEM; the lidar there is tree canopy only). Handrails on both flights and the landing's open S and W sides. |
| 6 (low) | Old ΚΑΘ letters | Not modelled; noted in NOTES.md "Uncertain". |
| 7 (low) | Hidden duplicate coping | The massing coping ring is dropped (`BUILD_COPING_RING = False`); `F_Coping` covers every wall top. Massing 280 → 140 tris; SHADOW 140. |
| 8 (low) | Sign style | Integrator: add a `data/signs.json` entry for `greek_house_27630033` / `SIGN_1` (lilac / pink letters, white outline) if the default reads wrong. |

After the fixes: `hero.mjs verify --accept-iou` (waiver text updated to 69 cells) gives roof median 0.04 m, p95 0.16 m,
0 model-only cells, 69 lidar-only cells and `iou_lidar_tolerant` **0.9043** (up from 0.9015), ok. `hero.mjs stats`: ok,
7,384 tris, 40 objects, 8 materials, SHADOW 140, COLLIDER 5,758 (not collapsed). Pack: ok, 8 meshes / 8 primitives,
7,372 tris, 251 kB, glass ids 8 open / 116 punched.
