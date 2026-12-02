# Multiplayer

Everyone who opens the site with a server configured shares one world: they see each other walk, fly and
(later) swing and drive, with names over their heads. The same server keeps a small persistent shared state
(the Fence paint, buggy race results) that later features plug into.

| Piece | Where |
|---|---|
| Server (Node + `ws`) | `server/` (its own `package.json`; `npm run server`) |
| Wire protocol, limits, validation shared by both sides | `src/net/protocol.ts` (no imports, so Node loads it directly) |
| Browser client | `src/net/` (`startMultiplayer()` in `src/net/index.ts`; its own chunk, ~24 kB, 8 kB gzipped) |
| Tests | `server/test/` (`npm run test:server`) |

## Run it locally

```
npm run server                         # ws://localhost:8787, state in server/data/
npm run dev                            # then open http://localhost:5173/?server=ws://localhost:8787
```

`npm run server` installs the server's one dependency (`ws`) into `server/node_modules` the first time. The
server runs on Node's built-in TypeScript support (Node ≥ 22.18; developed on 24), so there is no build step.
Options, as flags after `npm run server --` or as environment variables:

| Flag | Env | Default | |
|---|---|---|---|
| `--port` | `PORT` | 8787 | 0 picks a free port |
| `--host` | `HOST` | 0.0.0.0 | |
| `--data` | `CMUSIM_DATA` | `server/data` | `none` keeps everything in memory |
| `--max-players` | `MAX_PLAYERS` | 64 | |
| `--max-per-ip` | `MAX_PER_IP` | 8 | simultaneous connections |
| `--origins` | `CMUSIM_ORIGINS` | any | comma-separated allowed `Origin`s; set it in production |
| `--trust-proxy` | `TRUST_PROXY=1` | off | client IP from `X-Forwarded-For` (only behind a proxy you control) |
| `--snapshot-ms` | `CMUSIM_SNAPSHOT_MS` | 5000 | `state.json` period |
| `--quiet` | | | no join/leave lines |

The server prints `{"listening": <port>}` once ready, logs joins, leaves and kicks, and answers `GET /health`
with `{ok, players, uptime, seq}`. Ctrl+C saves the state and closes.

Which server the page uses:

- `?server=ws://host:port` (or `wss://`, or `http(s)://`, which is turned into `ws(s)://`);
- `?server` alone: port 8787 on the page's own host;
- `?server=off`: single-player even when a default is built in;
- otherwise `VITE_CMUSIM_SERVER` at build time (e.g. `VITE_CMUSIM_SERVER=wss://mp.example.com npm run build`);
- with none of these the multiplayer chunk is never loaded.

If the server can't be reached the game stays single-player: one `[net] ... unreachable, playing offline`
line, then quiet retries with backoff (1 s doubling to 30 s, jittered). The browser itself still logs a failed
WebSocket connection per attempt; the backoff keeps that to about two a minute.

## Protocol

JSON text frames, one message per frame, each an object with a short `t` tag. Positions are three.js world
metres (X east, Y up, Z south) rounded to centimetres; angles to milliradians.

State tuple (`StateTuple`, 11 numbers): `[x, y, z, vx, vy, vz, heading, pitch, mode, grounded, speed]`, with
`mode` an index into `['walk', 'fly', 'swing', 'drive']` and `grounded` 0 or 1.

Client → server

| `t` | Fields | |
|---|---|---|
| `hello` | `v` (protocol version, 1), `name?`, `costume?`, `tok?` (session token from an earlier `welcome`) | must be the first message, within 5 s |
| `s` | `d` (StateTuple), `a` (anim id), `tp?` (1 = teleport) | local player, ≤ 15 Hz, only when the quantized state changed |
| `name` | `name` | rename (≤ 1 per 2 s) |
| `costume` | `costume` | short token |
| `ping` | `c` (client clock) | every 2 s; clock sync and RTT |
| `sub` / `unsub` | `k` | shared-state key |
| `op` | `k`, `o` (the op), `r?` (request id) | shared-state write |

Server → client

| `t` | Fields | |
|---|---|---|
| `welcome` | `id`, `uid`, `tok`, `name` (as accepted), `ts` (server clock), `hz`, `send`, `players` (roster, with `uid`), `limits` | |
| `join` / `leave` | `id`, `name`, `costume?`, `uid` / `id` | |
| `name` / `costume` | `id`, `name` / `costume` | |
| `S` | `ts`, `p`: `[id, ...StateTuple, anim, teleportCount, age][]` | snapshot; sample time = `ts - age` |
| `pong` | `c` (echo), `s` (server clock) | |
| `sv` | `k`, `v` | full value, after `sub` |
| `so` | `k`, `o`, `v?`, `by` (the sender's `uid`), `r?` | an applied op (`v` unless the key is a delta key) |
| `sr` | `k`, `c` (`unknown-key`, `invalid`, `rate`, `limit`), `r?` | rejected op or subscription |
| `err` | `c` (`rate`, `speed`, `state`, `version`, `unknown`) | at most one per code per second |
| `full` | `max` | then close 4003 |

Close codes: 4002 protocol version, 4003 world full, 4004 no hello, 4005 malformed message, 4008 rate limit,
4010 server shutting down.

### Timing and interest management

- The client sends its state at most 15 Hz and only when it changed, so a player standing still costs nothing.
- The server ticks at 15 Hz. For each receiver it sends every other player whose state changed since it last sent
  it, by distance: < 60 m every tick (15 Hz), < 150 m every 2nd (7.5 Hz), < 300 m every 3rd (5 Hz), beyond that
  every 30th (0.5 Hz, enough for the minimap). A player seen for the first time is sent at once. Ticks are
  staggered by player id so the tiers spread out.
- Clients estimate the server clock from pings (the lowest-RTT sample of the last eight, slewed) and draw each
  remote player at `serverNow - delay`, where the delay is at least 100 ms and 1.5 × that player's recent sample
  spacing (so far players at 5 Hz still have two samples to interpolate between). Past the newest sample they
  extrapolate along its velocity for at most 250 ms, then hold. Heading interpolates along the short arc. A
  teleport (the counter changed, or a jump over 60 m) snaps instead of sliding.
- Measured on localhost by the end-to-end test (several runs, on a busy machine): median 120–145 ms between a
  player's true position and where others draw it (100 ms delay + the send cadence), drawn speed never above
  ~2x the true 4 m/s between frames (no jumps), and a far (1 km) client got 1 update of a runner where a near one got 22–27.

### Validation and limits

| Check | Limit | On violation |
|---|---|---|
| Message rate per connection | token bucket, 40/s, burst 80 | dropped + `err rate`; > 150 drops in 10 s → close 4008 |
| Message size | 8 KiB (`maxPayload`) | connection closed |
| Binary frames, non-JSON, missing `t`, anything before `hello` | | close 4005 |
| Players | 64 | `full`, close 4003 |
| Connections per IP | 8 | HTTP upgrade refused |
| Origin | `--origins` list, when set | upgrade refused |
| State shape | 11 finite numbers, inside ±5 km horizontally and −500…3000 m vertically, valid mode, \|v\| ≤ 1000 | `err state`, ignored |
| Movement | budget refilled at 120 m/s (fly sprint is 75), capped at 190 m | a longer jump counts as a teleport |
| Teleports | 1 per 2 s, burst 3 | over that: `err speed`, state ignored (the client resumes once a teleport token is back) |
| Names | NFKC; control, format and private-use characters, `<>"'\`` and backslash removed; whitespace collapsed; ≤ 20 code points; empty → "Guest N" | |
| Anim / costume ids | `[a-z0-9_-]`, ≤ 16 / 24 chars | replaced by `idle` / dropped |
| Shared-state ops | per key spec (default 10/s per client, burst 2×), and 30/s (burst 60) per client across all keys, plus the key's validator | `sr rate` / `sr invalid` |
| Shared-state keys | a client writes at most 32 distinct keys and holds at most 32 subscriptions; a `prefix:*` family holds at most `maxKeys` names (default 64, `counter:*` 16) | `sr limit` |
| Liveness | WebSocket ping every 10 s | no pong by the next ping → terminated |

The server trusts nothing a client says about other players and never echoes raw client strings except
sanitized names. It does not authenticate anyone: names are unverified and anyone can join.

## Shared state

A key/value store on the server with an append-only event log; the client side is `SharedStateClient`
(`src/net/shared.ts`), reached as `multiplayer.shared`.

```ts
// server/src/keys.ts: one registration per key or key family
store.registerKey('fence', {
  initial: () => ({ strokes: [] }),
  validate: (op, client, state) => /* check every field of the untrusted op */ true,
  apply: (state, op, client) => /* new state; also used to replay the log at startup (client = null) */ state,
  maxOpsPerSec: 20,   // per client
  persist: true,      // log ops + snapshot the value
  delta: true,        // broadcast only ops (big values); clients register the same reducer
});

// browser
const off = net.shared.subscribe('fence', (value, op) => { /* full value on (re)subscribe, then every op */ });
net.shared.send('fence', { x, y, colour });
net.client.shared.reducer('fence', applyFenceOp);     // for delta keys, and so offline play still works
net.client.shared.onReject((key, code) => { /* 'invalid' | 'rate' | 'unknown-key' | 'limit' */ });
```

- Keys are exact names or `prefix:*` families (`race:*`). Unknown keys are refused.
- `counter:*` (op `{add: -10..10}`) is registered as the template and test key, capped at 16 names.
- A key is stored (and snapshotted) only once an op on it is applied: `sub` on an unwritten key sends its
  initial value and stores nothing, so subscribing cannot grow the store.
- Persistence lives in `--data`: `events.jsonl` gets one line per accepted op on a persistent key
  (`{seq, ts, k, o, by}`) and one per `store.appendEvent(type, data)` (`{seq, ts, e, d}`; race results go here,
  read back with `store.readEvents({type})`). Ops are appended (one synchronous write per event-loop turn)
  before they are broadcast, so anything a client saw acknowledged survives a crash. `state.json` is an atomic
  snapshot (temp file + rename; written asynchronously every 5 s while dirty, synchronously on shutdown); startup loads it and replays newer log
  lines. The log is never rewritten; archive it by hand if it ever gets large.
- Values travel whole on `sub` and (for non-delta keys) with every op, and `state.json` is rewritten whole: keep
  non-delta values small, and give big ones (the fence bitmap) `delta: true` and, if needed, their own storage.
- After a reconnect the client resubscribes every key and gets fresh values.
- Identity: `id` is the connection (players, snapshots; numbered from a random start, so never reused across
  restarts). Shared state uses `uid`, a stable identity: the server issues a random session token in `welcome`, the
  client keeps it in sessionStorage (per tab) and sends it back in `hello`, and `uid = 'u' + sha256(token)[0..15]`.
  A reconnect, a reload or a server restart keeps the uid (a racer keeps their race); a token another live
  connection holds gets a fresh one. Ops are stamped `by: uid`, so a stranger can never inherit a racer or a lobby.
- Keys can list `members(state)` and `onGone(state, who)`: every few seconds the World applies `onGone`'s ops as
  each member not connected for `--member-grace-ms` (default 30 s; also counted from startup). The race key uses it:
  a racer who is gone leaves (a lobby hands the host on or closes, a running race marks them DNF).
- The race key refuses ops that change nothing (`invalid`: never logged or broadcast), allows 4 ops/s, and one IP
  hosts at most `RACE.maxRacesPerIp` (3) live races; the race HUD shows a toast for each rejection.

## Integration (`src/app/social.ts`)

`src/main.ts` calls `startSocial()` after the spawn and before the warm-up (so the avatar programs compile in the
loader). It builds the local avatar on the `Player` and, only with `?server[=ws://host:port]` or
`VITE_CMUSIM_SERVER` (`?server=off` plays alone), imports this chunk and calls:

```ts
net = m.startMultiplayer({
  url, scene, camera, source: player,          // the Player is the PlayerStateSource (src/player/state.ts)
  name, costume, createAvatar,                 // src/avatar: remote players are the same CMU student
  anim: () => me.avatar.anim,                  // the clip the local avatar plays is what others see
});
```

Per frame `net.update(dt)` runs after `player.update(dt)`; `cmusim.teleport()` calls `net.teleported()`; the name
prompt on the loader (`src/ui/nameEntry.ts`, `localStorage['cmusim:name']`) renames live through `net.setName()`.
`cmusim.net` is the `Multiplayer`, and `cmusim.players` (its `PlayersSource`) feeds the minimap.

Remote avatars: nearest 16 within 300 m are drawn (one draw each plus a name sprite with the placeholder),
`userData.dynamic`, shadows only within 40 m (C2), `'cmusim:scene-changed'` on every add and remove (C4).

## Growing past one room

`World` (`server/src/world.ts`) is one room and holds nothing global except the store. Interest management is
an all-pairs distance check, fine to a few hundred players (64 × 64 × 15 Hz is ~60k distance checks a second).
Past that: a 64 m grid (C3 cells) for the neighbour query, then several `World`s behind one router, picked by
area or load, sharing the `SharedStore` (or a database). Binary snapshots (≈ 30 bytes per player instead of ≈ 70)
are the next bandwidth step; the protocol version in `hello` lets old clients be refused cleanly.

## Hosting plan (not done; needs the owner's go-ahead)

Nothing has been deployed, bought or signed up for. Prices are approximate list prices as of late 2026, from
memory; check them before choosing.

The game is two pieces: the static site (`npm run build` → `dist/`, ~15 MB with data and models) and the
WebSocket server (one small Node process with a little disk). Bandwidth is modest: a snapshot entry is ≈ 70 bytes,
so a player surrounded by 15 moving players receives ≈ 17 kB/s and sends ≈ 1.5 kB/s. Ten players online around the
clock is on the order of 0.5 TB a month of server egress; a casual audience is far less.

Static site (any of these is free at this size): Cloudflare Pages, Netlify, GitHub Pages, Vercel. Cloudflare Pages
has unlimited bandwidth on the free plan and a 25 MiB per-file limit (our largest file is well under that).

WebSocket server:

| Option | Cost / month | Pros | Cons |
|---|---|---|---|
| Fly.io, 1 × shared-cpu-1x 256 MB + 1 GB volume | ≈ $2–3 | WebSockets and TLS built in, regions near Pittsburgh (`iad`, `ewr`), deploy from a Dockerfile | volume is single-machine; small accounts may need a card on file |
| Hetzner Cloud CX22 (2 vCPU, 4 GB) + Caddy for TLS | ≈ €4–5 | most headroom per dollar, plain VM, US regions (Ashburn) | you patch the OS and run the service (systemd) |
| DigitalOcean / Vultr / Linode smallest droplet | ≈ $4–6 | same VM model, very well documented | same upkeep as Hetzner |
| Railway (Hobby) | $5 includes usage | git-push deploys, volumes | usage-based billing beyond the included amount |
| Render (Starter web service + disk) | ≈ $7 + $0.25/GB | simple, WebSockets supported | the free tier sleeps after idle and has no disk, so it isn't usable for this |
| Cloudflare Durable Objects (Workers Paid) | $5 base | edge, scales to zero, storage included | needs a port of `World`/`SharedStore` to the Durable Object API |

Domain: a `.com` is ≈ $10–12 a year (Cloudflare Registrar sells at cost). A name containing "CMU" or "Carnegie
Mellon" may touch the university's trademarks; check its policy before registering one.

Suggested setup: static site on Cloudflare Pages (free) built with `VITE_CMUSIM_SERVER=wss://mp.<domain>`, the
server on one Fly.io machine with a 1 GB volume mounted at `/data` (`CMUSIM_DATA=/data`,
`CMUSIM_ORIGINS=https://<domain>`, `TRUST_PROXY=1`), with a `/health` check. That's about $3 a month plus the
domain. A Hetzner VM with Caddy is the alternative if a plain server is preferred. Before going public: set
`CMUSIM_ORIGINS`, decide on a name filter or report flow, and back up `events.jsonl` (it is the paint and race history).

A minimal container for any of the container hosts (with a `.dockerignore` that lists `server/node_modules` and
`server/data`):

```dockerfile
FROM node:24-slim
WORKDIR /app
COPY src/net/protocol.ts src/net/protocol.ts
COPY server/package.json server/package-lock.json server/
RUN cd server && npm ci --omit=dev
COPY server server
ENV PORT=8080 CMUSIM_DATA=/data
EXPOSE 8080
CMD ["node", "server/index.ts"]
```
