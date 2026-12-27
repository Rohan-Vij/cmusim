# CMU Sim multiplayer server (server/, docs/DEPLOY.md). Built by `npm run deploy:server` (fly.toml) and
# `npm run deploy:server:dev` (fly.dev.toml) on Fly's builders; locally: docker build -t cmusim-mp .
# Node runs the TypeScript sources directly (type stripping), so there is no build step. The server also loads a
# few files from outside server/: the wire protocol and name filter (src/net), the race and Fence rules
# (src/race/core.ts, src/fence/core.ts) and their data. .dockerignore lets only those in.
FROM node:24-slim

ENV NODE_ENV=production
WORKDIR /app

# dependencies first (one: ws), so code changes reuse this layer
COPY server/package.json server/package-lock.json server/
RUN cd server && npm ci --omit=dev --no-audit --no-fund && npm cache clean --force

COPY src/net/protocol.ts src/net/nameFilter.ts src/net/
COPY src/race/core.ts src/race/
COPY src/fence/core.ts src/fence/
COPY data/race/course.json data/race/street_course.json data/race/
COPY data/fence/placement.json data/fence/
COPY data/name_filter.json data/
COPY server server

# state lives on the volume mounted at /data (fly.toml [mounts]); PORT matches http_service.internal_port
ENV PORT=8080 HOST=0.0.0.0 CMUSIM_DATA=/data
EXPOSE 8080
# SIGTERM / SIGINT save state.json before exiting (server/index.ts)
CMD ["node", "server/index.ts"]
