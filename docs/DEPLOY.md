# Deploying CMU Sim

Two public environments plus local development:

| | Production | Dev | Local |
|---|---|---|---|
| Site | https://cmusim.com (www redirects to it) | https://dev.cmusim.com | http://localhost:5173 |
| Static host | Cloudflare Worker `cmusim` (static assets) | Cloudflare Worker `cmusim-dev` | `npm run dev` |
| Git branch (GitHub `Rohan-Vij/cmusim`) | `main` | `dev` | local `main` |
| Build | `npm run build:prod` | `npm run build:dev` | `npm run build` / `npm run dev` |
| Multiplayer | wss://mp.cmusim.com (Fly app `cmusim-mp`, always on) | wss://mp-dev.cmusim.com (Fly app `cmusim-mp-dev`, stops when idle) | `npm run server`, then `?server` |
| Developer tools | off | on, plus a DEV badge | on |

```
                         GitHub Rohan-Vij/cmusim
                   main ───────┐          ┌─────── dev
                               v          v
                   Workers Builds        Workers Builds
                   build:prod            build:dev
                               v          v
 browser ── https ──> cmusim.com        dev.cmusim.com      (Cloudflare Workers static assets: dist/ + _headers)
    │                 www.cmusim.com ─301─> cmusim.com      (Cloudflare Redirect Rule)
    │
    └──── wss ──────> mp.cmusim.com     mp-dev.cmusim.com   (DNS only: CNAME to <app>.fly.dev)
                          v                  v
                   Fly app cmusim-mp   Fly app cmusim-mp-dev   (iad, Dockerfile, node server/index.ts)
                   1 machine, always   1 machine, auto stop/start
                   volume /data 1 GB   volume /data 1 GB
                   (state.json, events.jsonl, fence/, bans.json, backups/)
```

Nothing here deploys by itself from this repo: the static sites deploy when GitHub `main` / `dev` change (Workers
Builds), and the servers deploy when someone runs `npm run deploy:server` / `npm run deploy:server:dev`.

## Build modes

`vite.config.ts` reads `VITE_CMUSIM_ENV` (`production`, `dev` or `local`), from the environment or from
`--mode prod` / `--mode dev`, which is what `npm run build:prod` / `npm run build:dev` pass. Default `local`, so
`npm run dev` and `npm run build` behave as before. `src/app/buildMode.ts` is the runtime side.

| | production | dev | local |
|---|---|---|---|
| Multiplayer server built in | `wss://mp.cmusim.com` | `wss://mp-dev.cmusim.com` | none |
| `?server=` override, `?server=off` | ignored | yes | yes |
| `?bench`, `?stress`/`&crowd`, `?debug`, backquote debug view, `?cinematic`, `?warm`, `?raceline` | removed from the URL at boot, never loaded | yes | yes |
| `?perf` frame overlay | yes (read-only, harmless) | yes | yes |
| Feedback tool (G / L, dev-server endpoint) | not installed | yes (no endpoint on the static site: it downloads JSONL) | yes |
| `console.log` / `info` / `debug` | silenced (warnings and errors stay) | yes | yes |
| Source maps | none | yes (`.js.map`) | none |
| `_headers` | as in `public/_headers` | plus `X-Robots-Tag: noindex`; the CSP lets `?server=` reach any `ws(s)://` | not used |
| DEV badge (top right) | no | yes | no |

`VITE_CMUSIM_SERVER=<url>` at build time replaces the built-in server of any mode (empty = single-player).
The gating is folded at build time: the production main chunk has no debug or feedback entry points, and its size
stays inside the main-chunk budget (ARCHITECTURE.md, "Performance budgets"; about 1,053,240 B for production,
1,053,296 B for dev, 1,053,010 B for local, against 1,058,857 B).

## Release flow

1. Work on local `main` with `npm run dev` + `npm run server` as always.
2. The publish script mirrors local `main` to GitHub `dev`. Workers Builds builds `cmusim-dev` (`build:dev`) and
   https://dev.cmusim.com updates in a minute or two.
3. If the server changed: `npm run deploy:server:dev`. Test on dev.cmusim.com (the DEV badge says which server it
   uses; hover it).
4. Release: the publish script promotes to GitHub `main`; Workers Builds deploys `cmusim`. If the server changed,
   run `npm run deploy:server` first when the change is backwards compatible, or bump `PROTOCOL_VERSION`
   (`src/net/protocol.ts`) so old tabs are refused cleanly instead of misbehaving.

Server deploys restart the machine: players see "disconnected, reconnecting" for a few seconds and keep their
identity (session token), races and paint (persisted on the volume).

## First-time setup

Do these in order. Nothing costs money except Fly (about $3 to $5 a month for both apps) and the domain renewal.

### 1. Cloudflare: add the site

1. dash.cloudflare.com → Add a domain → `cmusim.com` → Free plan. Let it import the existing DNS records, then
   delete any GoDaddy parking records (A records for `@` pointing at GoDaddy, `www` CNAME to the parking page).
2. Note the two nameservers Cloudflare assigns (`<name>.ns.cloudflare.com`).

### 2. GoDaddy: point the domain at Cloudflare

1. GoDaddy → My Products → cmusim.com → DNS → Nameservers → Change → "I'll use my own nameservers" → enter the two
   Cloudflare nameservers → Save.
2. If DNSSEC is on at GoDaddy, turn it off first (it can be enabled again from Cloudflare later).
3. Wait until Cloudflare shows the zone as Active (minutes to a few hours; Cloudflare emails when it is).

### 3. Cloudflare Workers: the two sites

The production Worker `cmusim` exists (Workers Builds, connected to GitHub `Rohan-Vij/cmusim`). Its settings
(Workers & Pages → cmusim → Settings → Build):

| Setting | `cmusim` | `cmusim-dev` |
|---|---|---|
| Git repository | `Rohan-Vij/cmusim` | `Rohan-Vij/cmusim` |
| Branch (production branch) | `main` | `dev` |
| Build command | `npm ci && npm run build:prod` | `npm ci && npm run build:dev` |
| Deploy command | `npx wrangler deploy` | `npx wrangler deploy --config wrangler.dev.jsonc` |
| Non-production branch builds | off | off |
| Root directory | `/` (empty) | `/` (empty) |
| Build variables | `NODE_VERSION` = `24` | `NODE_VERSION` = `24` |
| Wrangler config | `wrangler.jsonc` (name `cmusim`) | `wrangler.dev.jsonc` (name `cmusim-dev`) |

Create `cmusim-dev` the same way: Workers & Pages → Create → Import a repository → `Rohan-Vij/cmusim`, name
`cmusim-dev`, then set the fields above. Leave non-production branch builds off on both, so pushes to other
branches don't upload preview versions built with the wrong mode. No runtime variables or secrets are needed: the
environment is baked in by the build command.

Both configs are assets-only Workers (no script): `assets.directory` is `./dist`, and `not_found_handling` is
`404-page` (the app is one page whose state lives in the query string; anything else gets `public/404.html`).
Check either locally without logging in: `npm run build:prod && npx wrangler deploy --dry-run` (and
`npm run build:dev && npx wrangler deploy --dry-run --config wrangler.dev.jsonc`).

### 4. Custom domains and the www redirect

1. Workers & Pages → cmusim → Settings → Domains & Routes → Add → Custom domain → `cmusim.com`; again for
   `www.cmusim.com`. Cloudflare creates the DNS records and certificates.
2. cmusim-dev → Custom domain → `dev.cmusim.com`.
3. www → apex: Rules → Redirect Rules → Create rule → template "Redirect from WWW to root" (or: when hostname
   equals `www.cmusim.com`, dynamic redirect to `concat("https://cmusim.com", http.request.uri.path)`, 301, preserve
   query string). Static-asset `_redirects` files only match paths, never hostnames, so this has to be a rule.
4. Optional, once the custom domains work: turn off the `workers.dev` route of `cmusim` (Settings → Domains &
   Routes) so there is a single public address.

### 5. Fly.io: the two servers

flyctl is installed at `~/.fly/bin/flyctl` (the npm scripts find it there through `scripts/fly.mjs`; elsewhere use
`flyctl` or `node scripts/fly.mjs <args>`). Logged in as the `personal` org. From the repository root:

```sh
# admin tokens: one per app, kept in a password manager, never committed
node -e "console.log(require('crypto').randomBytes(24).toString('base64url'))"

# production
flyctl apps create cmusim-mp --org personal
flyctl volumes create cmusim_data --app cmusim-mp --region iad --size 1 --yes
flyctl secrets set CMUSIM_ADMIN_TOKEN=<prod token> --app cmusim-mp --stage
npm run deploy:server                      # flyctl deploy --config fly.toml --ha=false
flyctl certs add mp.cmusim.com --app cmusim-mp

# dev
flyctl apps create cmusim-mp-dev --org personal
flyctl volumes create cmusim_dev_data --app cmusim-mp-dev --region iad --size 1 --yes
flyctl secrets set CMUSIM_ADMIN_TOKEN=<dev token> --app cmusim-mp-dev --stage
npm run deploy:server:dev                  # flyctl deploy --config fly.dev.toml --ha=false
flyctl certs add mp-dev.cmusim.com --app cmusim-mp-dev
```

`--ha=false` matters: the world lives on one volume, so each app runs exactly one machine (a second machine
would be a second, separate world).

### 6. Cloudflare DNS for the servers

In Cloudflare → cmusim.com → DNS → Records, add (both **DNS only**, grey cloud, so Fly terminates TLS and issues
the certificate):

| Type | Name | Target | Proxy |
|---|---|---|---|
| CNAME | `mp` | `cmusim-mp.fly.dev` | DNS only |
| CNAME | `mp-dev` | `cmusim-mp-dev.fly.dev` | DNS only |

If `flyctl certs show mp.cmusim.com --app cmusim-mp` asks for it, also add the `_acme-challenge.mp` CNAME it prints
(DNS only). Check: `curl https://mp.cmusim.com/health` answers `{"ok":true,...}`, then open https://cmusim.com and
look for `multiplayer | wss://mp.cmusim.com` in the loader.

### Secrets

| Secret | Where | What |
|---|---|---|
| `CMUSIM_ADMIN_TOKEN` | `flyctl secrets set ... --app cmusim-mp` and `--app cmusim-mp-dev` (different values) | operator API (/admin/) and the Fence's admin ops (wipe, rollback); 16+ characters. Unset = no admin access at all |

Rotate: `flyctl secrets set CMUSIM_ADMIN_TOKEN=<new> --app cmusim-mp` (restarts the machine). Secrets never go in
`fly.toml`, the repository, or a command you paste into a shared channel. `FENCE_ADMIN_TOKEN` (the older name) is
still read when `CMUSIM_ADMIN_TOKEN` is unset.

## Server configuration

`fly.toml` (production) and `fly.dev.toml` (dev) build the root `Dockerfile` (Node 24-slim, the server and the few
`src/` and `data/` files it loads; `.dockerignore` lets in nothing else). Settings:

| | cmusim-mp | cmusim-mp-dev |
|---|---|---|
| Machine | performance-1x (1 dedicated core), 2 GB, always on; shared CPUs throttle to a 6.25% baseline under sustained load (`min_machines_running = 1`) | shared-cpu-1x, 256 MB, `auto_stop_machines = "stop"`, `min_machines_running = 0` |
| Volume | `cmusim_data` → `/data`, snapshots kept 14 days | `cmusim_dev_data` → `/data`, 5 days |
| `CMUSIM_ORIGINS` | `https://cmusim.com,https://www.cmusim.com` | `https://dev.cmusim.com`, the Worker's `workers.dev` and version-preview URLs, `http://localhost:5173`, `http://localhost:4173` |
| `MAX_PLAYERS` / `MAX_PER_IP` | 150 / 12 | 32 / 12 |
| `TRUST_PROXY` | 1 (client IP from `Fly-Client-IP`) | 1 |
| `CMUSIM_BACKUP_DAYS` | 7 | 3 |
| Health check | `GET /health` every 30 s | every 60 s (does not keep the machine awake) |

The dev machine stops a few minutes after the last player leaves and starts on the next connection (a few seconds;
the client retries with backoff), so it costs about the volume ($0.15 a month) plus the minutes it runs.

`MAX_PER_IP` is 12 rather than the default 8 because campus networks put many players behind few addresses; the
race key still limits one IP to 3 live races, and every connection keeps its own message and op rate limits
(docs/MULTIPLAYER.md, "Validation and limits").

## Moderation

What players can put in front of others: a display name (≤ 20 characters), Fence paint, race lobbies. Defences:

- **Names.** `data/name_filter.json` (substring and whole-word lists plus an allow list), matched by
  `src/net/nameFilter.ts` after folding case, accents, look-alike letters, leetspeak, separators and repeated
  letters. The server is authoritative: a blocked name at join becomes "Guest N", a blocked rename is refused
  (`err name`). The loader's name prompt runs the same filter and says "not allowed here" instead of keeping the
  name. Test names with `node scripts/name-filter.mjs "name"`; edit the JSON and redeploy the server to change it.
- **Rate limits** (existing): per connection 40 msgs/s, renames 1 per 2 s, shared-state ops 30/s; per Fence author
  8 strokes/s and 90 points/s (burst 24 / 360), 12 ops/s at the registry; race ops 4/s, 3 live races per IP;
  8 KiB messages; connections per IP (`MAX_PER_IP`). Abusers who reconnect get a new identity but keep their IP.
- **Operator API** on the server (`server/src/admin.ts`), bearer `CMUSIM_ADMIN_TOKEN`, through
  `scripts/server-admin.mjs` (`CMUSIM_ADMIN_TOKEN=<token> node scripts/server-admin.mjs <command> [--dev]`):

| Command | Does |
|---|---|
| `status`, `players` | who is online: connection id, identity (`uid`), name, IP, position |
| `kick --id N` / `--uid U` / `--ip A` | closes their connections (close code 4009) |
| `ban --ip A [--hours H] [--note T]`, `ban --uid U`, `unban`, `bans` | IP bans are refused at the WebSocket upgrade; uid bans at join (weaker: a new tab is a new uid). Stored in `/data/bans.json` |
| `fence [--author U] [--limit N]` | recent strokes of the current coat with their authors, and per-author totals with the last name seen |
| `fence-rollback --author U` | removes everything one identity painted in this coat (the raster is rebuilt from the log) |
| `fence-rollback --since Q` | removes every stroke from sequence number Q on (a raid: find Q in `fence`) |
| `fence-rollback --ids a,b` | removes single strokes |
| `fence-repaint` | the full wipe: a fresh coat (new epoch); the old strokes stay in the log |

Every admin action is logged (`flyctl logs --app cmusim-mp`), join lines carry the uid
(`join #123 u1a2b3c... "name" from 1.2.3.4`), and Fence admin ops are recorded in `fence/log.jsonl`.

**Reports.** There is no in-game report button yet. Until there is, publish one contact (an email address or a
form) on the site or the repository page, and handle a report like this: find the player in `players` (by name)
or the painter in `fence` (by area and time) → `fence-rollback --author <uid>` for paint → `kick`, then `ban --ip`
for repeat or serious abuse (`--hours 24` first) → add a name that slipped through to `data/name_filter.json`.

## Backups

Three layers, all of the same files (`state.json`, `events.jsonl`, `bans.json`, `fence/meta.json`,
`fence/log.jsonl`, `fence/raster.bin.gz`, `fence/atlas.png`):

1. **Daily copy on the volume**: the server copies them to `/data/backups/<YYYY-MM-DD>/` once a day (UTC) and keeps
   `CMUSIM_BACKUP_DAYS` days. Protects against a bad rollback or a corrupted file, not against losing the volume.
2. **Fly volume snapshots**: daily, kept 14 days (prod). `flyctl volumes snapshots list <vol id>`; restore with
   `flyctl volumes create cmusim_data --snapshot-id <id> --app cmusim-mp --region iad` and redeploy.
3. **Off-machine export**: `CMUSIM_ADMIN_TOKEN=<token> npm run server:backup` (prod; `-- --dev` for dev) writes
   `backups/mp.cmusim.com/<timestamp>/...` (git-ignored). Run it nightly from any machine, e.g. Windows Task
   Scheduler with `cmd /c "cd /d <repo> && set CMUSIM_ADMIN_TOKEN=<token> && npm run server:backup"`, or a scheduled
   CI job that keeps the token as a CI secret. Without the API: `flyctl ssh sftp get /data/events.jsonl --app cmusim-mp`
   (one file per call), or `flyctl ssh sftp shell --app cmusim-mp`.

Restore from files: `flyctl ssh sftp shell --app cmusim-mp`, `put` the files under `/data` (the volume), then
`flyctl machine restart --app cmusim-mp`. The server loads `state.json` and replays newer `events.jsonl` lines; the
Fence reloads `fence/meta.json`, its raster and log.

## Rolling back

- **A site release**: Workers & Pages → cmusim → Deployments → pick the previous version → Rollback (instant). Or
  `npx wrangler rollback` from a logged-in shell. Then fix forward through `dev` as usual; the next push to `main`
  deploys normally. The same for `cmusim-dev`.
- **A server release**: `flyctl releases --app cmusim-mp --image` lists the images; redeploy the previous one with
  `flyctl deploy --config fly.toml --image <image ref> --ha=false`. State on the volume is untouched by deploys.
- **Data**: see Backups. Fence vandalism is undone with `fence-rollback`, not a restore.
- **Everything at once** (e.g. an incompatible protocol change): roll back the server first, then the site.

## Limits checked

Workers static assets: 25 MiB per file, 20,000 files per version (Free). The production build is 82 files, about
26 MB in all, the largest `data/terrain.bin` at 4.3 MiB; the dev build adds source maps (108 files, about 34 MB, the
largest `assets/index-*.js.map` at 4.4 MiB). `_headers`: 100 rules and 2,000 characters per line at most (5 rules,
longest line under 600). Fly: one machine per app with its own volume.

## Response headers (`public/_headers`)

| Path | Cache-Control |
|---|---|
| `/`, `/index.html` | `public, max-age=0, must-revalidate` |
| `/assets/*` (content-hashed JS, CSS, fonts, workers) | `public, max-age=31536000, immutable` |
| `/models/*` (glb, not hashed) | `public, max-age=86400, stale-while-revalidate=604800` |
| `/data/*` (world JSON, terrain) | `public, max-age=300, must-revalidate` |

Every response also gets a Content-Security-Policy (scripts from the site only, plus `'wasm-unsafe-eval'` for the
meshopt decoder; connections to the site, the two `mp` hosts and Open-Meteo), a Permissions-Policy (no camera,
microphone, location, sensors or payment; fullscreen and gamepad for the site), `nosniff`, a referrer policy,
`Cross-Origin-Opener-Policy: same-origin` and HSTS. A new external service (an API, a font host) needs its origin
added to the CSP, or the browser blocks it.
